#!/usr/bin/env python3
"""Check developer setup for a separately selected product directory."""

import argparse
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import signal
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic


TOOLKIT = Path(__file__).resolve().parents[1]
DEFAULT_RECIPE = TOOLKIT / "recipes" / "web-product.json"
VERSION = r"(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}"
TOOL_VERSIONS = {
    "git": re.compile(rf"git version ({VERSION})(?: \(Apple Git-[0-9]+(?:\.[0-9]+)*\))?"),
    "node": re.compile(rf"v({VERSION})"),
}
LOGIN = r"[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}"
REPOSITORY = re.compile(rf"{LOGIN}/[A-Za-z0-9_.-]{{1,100}}")
OPERATIONS = ("read_repository_metadata", "push_existing_repository", "create_repository")
LOCAL_ENV = {"PATH": os.defpath, "LC_ALL": "C"}
GITHUB_HOST = "github.com"
INPUT_LIMIT = 16_384


class InputError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class ArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        # argparse's message can contain the user's unvalidated arguments.
        raise InputError("arguments", "Invalid command or options. Run `python3 tools/pm.py --help` for usage.")


def parse_args(argv):
    parser = ArgumentParser(prog="pm.py", description=__doc__, allow_abbrev=False)
    parser.add_argument("command", choices=["doctor"])
    parser.add_argument("--project", required=True, type=Path, help="Existing product directory")
    parser.add_argument("--recipe", type=Path, default=DEFAULT_RECIPE, help="Web product recipe JSON")
    parser.add_argument("--capabilities", type=Path, help="Optional GitHub connector capability declaration JSON")
    parser.add_argument("--agent", choices=["claude", "codex"], help="Require this agent executable to be present")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Report format")
    parser.add_argument("--probe-github", action="store_true", help="Opt in to GitHub CLI requests to github.com")
    parser.add_argument("--github-repo", metavar="OWNER/NAME", help="Explicit repository for the GitHub read probe")
    return parser.parse_args(argv)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError


def decode_json(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=reject_constant)


def load_input(path, label):
    try:
        if path.suffix != ".json" or path.name.lower().startswith(".env"):
            raise ValueError
        with open(path, "rb", opener=lambda name, flags: os.open(name, flags | os.O_NOFOLLOW | os.O_NONBLOCK)) as source:
            if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                raise ValueError
            data = source.read(INPUT_LIMIT + 1)
        if len(data) > INPUT_LIMIT:
            raise ValueError
        doc = decode_json(data)
        if not isinstance(doc, dict) or type(doc.get("schema_version")) is not int or doc["schema_version"] != 1:
            raise ValueError
        return doc
    except (OSError, ValueError, RecursionError):
        raise InputError(label, f"Use a readable {label} JSON file in schema version 1. See docs/getting-started.md.") from None


def load_recipe(path):
    doc = load_input(path, "recipe")
    versions = doc.get("minimum_versions")
    if (set(doc) != {"id", "schema_version", "minimum_versions"} or doc["id"] != "web-product"
            or not isinstance(versions, dict) or set(versions) != set(TOOL_VERSIONS)
            or any(not isinstance(value, str) or not re.fullmatch(VERSION, value) for value in versions.values())):
        raise InputError("recipe", "Use the web-product recipe schema with numeric Git and Node minimum versions.")
    return versions


def load_capabilities(path):
    if path is None:
        return {}
    doc = load_input(path, "capabilities")
    ops = doc.get("operations")
    if (set(doc) != {"schema_version", "interface", "operations"} or doc["interface"] != "github_connector"
            or not isinstance(ops, dict) or set(ops) - set(OPERATIONS)
            or any(value not in ("available", "unavailable", "unknown") for value in ops.values())):
        raise InputError("capabilities", "Use the GitHub connector capability schema in docs/getting-started.md.")
    return ops


def project_directory(path):
    try:
        project = path.resolve(strict=True)
        if not project.is_dir():
            raise ValueError
    except (OSError, ValueError, RuntimeError):
        raise InputError("project", "Pass an existing product directory with --project.") from None
    if project.is_relative_to(TOOLKIT) or TOOLKIT.is_relative_to(project):
        raise InputError("project", "Select a product directory separate from the toolkit checkout.")
    return project


def valid_repository(value):
    return (isinstance(value, str) and REPOSITORY.fullmatch(value) is not None
            and value.split("/", 1)[1] not in (".", ".."))


def find_tool(name, project):
    for entry in os.get_exec_path():
        directory = Path(entry)
        if not directory.is_absolute():
            continue
        try:
            directory = directory.resolve(strict=True)
            if directory.is_relative_to(project):
                continue
            candidate = shutil.which(name, path=str(directory))
            if candidate:
                executable = Path(candidate).resolve(strict=True)
                if not executable.is_relative_to(project) and executable.is_file():
                    return executable
        except (OSError, ValueError, RuntimeError):
            continue
    return None


def run_tool(executable, args, env, timeout, limit):
    """Capture a bounded response from one known command, outside the product."""
    deadline = monotonic() + timeout
    try:
        with subprocess.Popen([str(executable), *args], cwd="/", env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True) as process:
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(process.stdout, selectors.EVENT_READ)
                    output = bytearray()
                    while True:
                        if not selector.select(max(0, deadline - monotonic())):
                            return "timeout", b""
                        chunk = os.read(process.stdout.fileno(), min(8192, limit + 1 - len(output)))
                        if not chunk:
                            break
                        output.extend(chunk)
                        if len(output) > limit:
                            return "unexpected_output", b""
                if process.wait(timeout=max(0, deadline - monotonic())) != 0:
                    return "failed", b""
                return None, bytes(output)
            except subprocess.TimeoutExpired:
                return "timeout", b""
            finally:
                if process.returncode is None:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
    except OSError:
        return "failed", b""


def check(check_id, scope, status, message, **details):
    return {"id": check_id, "scope": scope, "status": status, "message": message, **details}


def version_check(name, minimum, project):
    tool = find_tool(name, project)
    advice = f"Put {name} {minimum} or later on PATH outside the product and rerun doctor."
    if tool is None:
        return check(name, "local_setup", "blocked", f"{name} was not found on the eligible PATH.",
                     reason="missing_tool", minimum_version=minimum, next_action=advice)
    failure, output = run_tool(tool, ["--version"], LOCAL_ENV, timeout=3, limit=512)
    match = TOOL_VERSIONS[name].fullmatch(output.decode("ascii", errors="replace").strip())
    if failure or match is None:
        return check(name, "local_setup", "unverified", f"Could not confirm the installed {name} version.",
                     reason=failure or "unexpected_output", minimum_version=minimum, next_action=advice)
    observed = match[1]
    supported = tuple(map(int, observed.split("."))) >= tuple(map(int, minimum.split(".")))
    status = "pass" if supported else "blocked"
    details = {} if supported else {"reason": "unsupported_version", "next_action": advice}
    return check(name, "local_setup", status, f"{name} {observed}. Recipe minimum {minimum}.",
                 observed_version=observed, minimum_version=minimum, **details)


def markers(project):
    for name in (".git", "package.json", ".env.example"):
        try:
            mode = (project / name).lstat().st_mode
            present = stat.S_ISREG(mode) or (name == ".git" and stat.S_ISDIR(mode))
            if present:
                yield check(name, "project_markers", "observed", f"{name} is present.")
            else:
                yield check(name, "project_markers", "unverified", f"{name} exists with an unexpected file type.")
        except FileNotFoundError:
            yield check(name, "project_markers", "absent", f"{name} is absent. A new product directory can be empty.")
        except OSError:
            yield check(name, "project_markers", "unverified", f"Could not check whether {name} is present.")


def agent_checks(name, project):
    if name is None:
        yield check("agent_cli", "agent", "not_checked", "No agent CLI was selected.")
    elif find_tool(name, project):
        yield check("agent_cli", "local_setup", "pass", f"The {name} executable was found on PATH.", agent=name)
    else:
        yield check("agent_cli", "local_setup", "blocked", f"The {name} executable was not found on the eligible PATH.",
                    agent=name, next_action=f"Put {name} on PATH outside the product and rerun doctor.")
    yield check("agent_runtime", "agent", "not_checked", "Agent version, sign-in, tools and runtime execution were not checked.")


def github_get(gh, endpoint, env):
    failure, output = run_tool(gh, ["api", "--hostname", GITHUB_HOST, "--method", "GET", endpoint], env,
                               timeout=8, limit=65_536)
    if failure:
        return failure, {}
    try:
        doc = decode_json(output)
        if isinstance(doc, dict):
            return None, doc
    except (ValueError, RecursionError):
        pass
    return "unexpected_output", {}


def github_probe(project, target):
    gh = find_tool("gh", project)
    if gh is None:
        return "missing_tool", None, None, {}
    # Pass existing environment credentials only. A clean config excludes saved
    # credentials, host routing overrides, aliases and custom HTTP socket settings.
    tokens = {key: os.environ[key] for key in ("GH_TOKEN", "GITHUB_TOKEN") if os.environ.get(key)}
    if not tokens:
        return "missing_environment_auth", None, None, {}
    try:
        temp_parent = Path(os.environ.get("TMPDIR") or "/tmp").resolve(strict=True)
        if temp_parent.is_relative_to(project):
            return "probe_environment_error", None, None, {}
        with TemporaryDirectory(prefix="pm-doctor-gh-", dir=temp_parent) as config:
            env = {**LOCAL_ENV, **tokens, "GH_HOST": GITHUB_HOST, "GH_CONFIG_DIR": config, "HOME": config,
                   "XDG_CACHE_HOME": config, "GH_PROMPT_DISABLED": "1", "GH_NO_UPDATE_NOTIFIER": "1",
                   "GH_NO_EXTENSION_UPDATE_NOTIFIER": "1", "GH_TELEMETRY": "false"}
            failure, user = github_get(gh, "user", env)
            login = user.get("login")
            if failure or not isinstance(login, str) or not re.fullmatch(LOGIN, login) or login in tokens.values():
                return failure or "unexpected_output", None, None, {}
            failure, repo = github_get(gh, f"repos/{target}", env)
            name = repo.get("full_name")
            if failure or not valid_repository(name) or name.lower() != target.lower():
                return None, login, failure or "unexpected_output", {}
            permissions = repo.get("permissions")
            return None, login, None, permissions if isinstance(permissions, dict) else {}
    except (OSError, ValueError, RuntimeError):
        return "probe_environment_error", None, None, {}


def github_checks(project, target):
    if target is None:
        yield check("github_account", "github_read_access", "not_checked", "GitHub CLI authentication was not checked.")
        yield check("github_repository_read", "github_read_access", "not_checked",
                    "Access to a specific repository was not checked.")
        yield check("github_repository_push", "github_repository_permission", "not_checked",
                    "General repository push permission was not checked.")
        return

    account_failure, login, repo_failure, permissions = github_probe(project, target)
    if account_failure:
        advice = {
            "missing_tool": "Put the GitHub CLI (gh) on PATH outside the product and rerun the probe.",
            "missing_environment_auth": "Supply an existing GH_TOKEN or GITHUB_TOKEN via your environment and rerun.",
            "probe_environment_error": "Set TMPDIR to a writable directory outside the product and rerun the probe.",
        }.get(account_failure, "Check gh, the supplied environment credential and connectivity to github.com, then rerun.")
        yield check("github_account", "github_read_access", "unverified", "GitHub account identity is unverified.",
                    reason=account_failure, next_action=advice)
        yield check("github_repository_read", "github_read_access", "unverified",
                    "Verify the GitHub account first to check access to the requested repository.", repository=target)
    else:
        yield check("github_account", "github_read_access", "pass", f"GitHub CLI authenticated as {login}.", login=login)
        if repo_failure:
            yield check("github_repository_read", "github_read_access", "unverified",
                        f"Read access to {target} is unverified.", repository=target, reason=repo_failure,
                        next_action="Check the owner/name, account access and credential permissions, then rerun.")
        else:
            yield check("github_repository_read", "github_read_access", "pass",
                        f"GitHub returned repository metadata for {target}.", repository=target)

    push = permissions.get("push")
    if type(push) is bool:
        yield check("github_repository_push", "github_repository_permission", "reported",
                    f"GitHub reports general repository push permission as {'allowed' if push else 'denied'}.",
                    permission="allowed" if push else "denied")
    else:
        yield check("github_repository_push", "github_repository_permission", "unverified",
                    "General repository push permission is unverified.")


def capability_checks(operations):
    alternatives = {
        "read_repository_metadata": "If you need repository metadata, use an authorized interface that can read it.",
        "push_existing_repository": "If you need to publish changes, use an authorized interface that can push to the target branch.",
        "create_repository": "If you need a new repository, use an authorized interface that offers creation, then select that repository.",
    }
    for name in OPERATIONS:
        claim = operations.get(name)
        if claim in ("available", "unavailable"):
            guidance = {"next_action": alternatives[name]} if claim == "unavailable" else {}
            yield check(name, "github_connector_operations", "declared", f"Connector manifest declares {claim}.",
                        declaration=claim, **guidance)
        else:
            yield check(name, "github_connector_operations", "unverified", "Connector operation is unverified.")


def doctor(args):
    if args.probe_github != (args.github_repo is not None):
        raise InputError("probe_opt_in", "Provide --probe-github and --github-repo OWNER/NAME together to permit a GitHub probe.")
    if args.probe_github and not valid_repository(args.github_repo):
        raise InputError("github_repo", "Use a GitHub repository in OWNER/NAME form.")
    if os.name != "posix":
        raise InputError("host", "Run doctor on a POSIX host such as Linux or macOS.")
    project = project_directory(args.project)
    versions = load_recipe(args.recipe)
    operations = load_capabilities(args.capabilities)

    checks = [check("project", "local_setup", "pass", "An existing product directory was selected.")]
    checks.extend(version_check(name, versions[name], project) for name in TOOL_VERSIONS)
    checks.extend(agent_checks(args.agent, project))
    checks.extend(markers(project))
    checks.extend(github_checks(project, args.github_repo))
    checks.extend(capability_checks(operations))
    checks.append(check("delivery_evidence", "product_delivery", "not_checked",
                        "Product tests, CI, release review and deployment evidence were not checked.",
                        next_action="Use the product and ai-shipping packs for lifecycle and release work."))

    required = {"local_setup"}
    if args.probe_github:
        required.add("github_read_access")
    ready = all(item["status"] == "pass" for item in checks if item["scope"] in required)
    return {"schema_version": 1, "scope": "local_setup_and_github_read_access" if args.probe_github else "local_setup",
            "recipe": "web-product", "status": "ready" if ready else "blocked", "exit_code": 0 if ready else 1,
            "checks": checks}


def print_report(report, output_format):
    if output_format == "json":
        print(json.dumps(report, indent=2))
    elif report["status"] == "invalid_input":
        print(report["error"]["message"], file=sys.stderr)
    else:
        print(f"{report['scope'].replace('_', ' ').capitalize()}: {report['status']}")
        for item in report["checks"]:
            print(f"[{item['status']}] {item['scope']}/{item['id']}: {item['message']}")
            if "next_action" in item:
                print(f"  Next: {item['next_action']}")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    output_format = "json" if ("--format=json" in argv or ("--format", "json") in zip(argv, argv[1:])) else "text"
    try:
        args = parse_args(argv)
        output_format = args.format
        report = doctor(args)
    except InputError as error:
        report = {"schema_version": 1, "scope": None, "recipe": None, "status": "invalid_input", "exit_code": 2,
                  "checks": [], "error": {"code": error.code, "message": str(error)}}
    print_report(report, output_format)
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())

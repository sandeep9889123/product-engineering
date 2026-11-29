#!/usr/bin/env python3
"""Exercise doctor through its CLI with isolated directories and simulated tool output."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]
SAMPLE_CAPABILITIES = ROOT / "recipes" / "examples" / "github-connector-capabilities.json"
SENSITIVE = "PRIVATE-test-marker"
ACCOUNT = "test-builder"
TARGET = "demo-owner/Web.Demo_1"


class DoctorTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.work = Path(scratch.name).resolve()
        self.project = self.work / "A product with spaces"
        self.project.mkdir()
        self.bin = self.work / "tool bin"
        self.bin.mkdir()
        self.env = {"PATH": str(self.bin), "TMPDIR": str(self.work)}
        self.calls = self.work / "calls.txt"
        self.binary("node", "print('v22.5.0')", ["--version"])
        self.binary("git", "print('git version 2.39.3 (Apple Git-151)')", ["--version"])

    def binary(self, name, body, expected_args=None, *, directory=None):
        target = (directory or self.bin) / name
        boilerplate = "import json, os, sys, time\n"
        if expected_args is not None:
            boilerplate += f"assert sys.argv[1:] == {expected_args!r}, sys.argv\n"
        target.write_text(f"#!{sys.executable} -I\n" + boilerplate + textwrap.dedent(body).lstrip(), encoding="utf-8")
        target.chmod(0o755)
        return target

    def json_input(self, name, data):
        path = self.work / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def cli(self, args, expected, *, cwd=None):
        result = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "tools" / "pm.py"), *map(str, args)],
                                cwd=cwd or self.work, env=self.env, capture_output=True, text=True, timeout=20)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, expected, output)
        self.assertNotIn(SENSITIVE, output)
        self.assertNotIn("Traceback", output)
        return result

    def doctor(self, expected, *options):
        result = self.cli(["doctor", "--project", self.project, "--format=json", *options], expected)
        self.assertEqual(result.stderr, "")
        report = json.loads(result.stdout)
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["exit_code"], expected)
        self.assertEqual(report["status"], ("ready", "blocked", "invalid_input")[expected])
        return report, {check["id"]: check for check in report["checks"]}

    def simulated_github(self, user_code=None, repo_code=None):
        user_code = user_code or f"print(json.dumps({{'login': {ACCOUNT!r}, 'extra': {SENSITIVE!r}}}))"
        repo_code = repo_code or (
            f"print(json.dumps({{'full_name': {TARGET.lower()!r}, 'permissions': {{'push': True}}, "
            f"'clone_url': 'https://{SENSITIVE}@github.com/demo-owner/web-demo'}}))"
        )
        auth_key = "GH_TOKEN" if "GH_TOKEN" in self.env else "GITHUB_TOKEN"
        self.binary("gh", f"""
            assert os.getcwd() == '/'
            assert sys.argv[1:-1] == ['api', '--hostname', 'github.com', '--method', 'GET']
            assert os.environ.get({auth_key!r}) == {SENSITIVE!r}
            assert os.environ['GH_HOST'] == 'github.com'
            assert os.environ['GH_PROMPT_DISABLED'] == '1'
            assert os.environ['GH_NO_UPDATE_NOTIFIER'] == '1'
            assert os.environ['GH_TELEMETRY'] == 'false'
            assert 'GH_REPO' not in os.environ
            assert 'GH_DEBUG' not in os.environ
            assert 'HTTPS_PROXY' not in os.environ
            config = os.environ['GH_CONFIG_DIR']
            assert config == os.environ['HOME'] and not os.listdir(config)
            endpoint = sys.argv[-1]
            assert endpoint in ('user', 'repos/' + {TARGET!r})
            with open({str(self.calls)!r}, 'a', encoding='utf-8') as out:
                out.write(endpoint + '\\n')
            if endpoint == 'user':
                {textwrap.indent(user_code, '    ').strip()}
            else:
                {textwrap.indent(repo_code, '    ').strip()}
            """)

    def probe(self, expected, *options):
        return self.doctor(expected, "--probe-github", "--github-repo", TARGET, *options)

    def test_default_setup_ready_in_empty_directory(self):
        self.env["GH_TOKEN"] = SENSITIVE
        self.simulated_github()
        report, checks = self.doctor(0)
        self.assertEqual(report["scope"], "local_setup")
        self.assertEqual(report["recipe"], "web-product")
        self.assertEqual(checks["git"]["observed_version"], "2.39.3")
        self.assertEqual(checks["node"]["minimum_version"], "22.0.0")
        for name in ("agent_cli", "agent_runtime", "github_account", "github_repository_read", "delivery_evidence"):
            self.assertEqual(checks[name]["status"], "not_checked")
        self.assertEqual(checks["create_repository"]["status"], "unverified")
        self.assertEqual(checks["package.json"]["status"], "absent")
        self.assertEqual(list(self.project.iterdir()), [])
        self.assertFalse(self.calls.exists())

    def test_text_reports_readiness_and_actions(self):
        okay = self.cli(["doctor", "--project", self.project], 0)
        self.assertIn("Local setup: ready", okay.stdout)
        self.assertIn("Product tests, CI, release review and deployment evidence were not checked.", okay.stdout)
        (self.bin / "node").unlink()
        blocked = self.cli(["doctor", "--project", self.project], 1)
        self.assertIn("Local setup: blocked", blocked.stdout)
        self.assertIn("Put node 22.0.0 or later on PATH", blocked.stdout)

    def test_rerun_after_missing_and_unsupported_tool(self):
        (self.bin / "node").unlink()
        _, checks = self.doctor(1)
        self.assertEqual(checks["node"]["reason"], "missing_tool")
        self.assertEqual(checks["git"]["status"], "pass")
        self.binary("node", "print('v9.99.0')", ["--version"])
        _, checks = self.doctor(1)
        self.assertEqual(checks["node"]["reason"], "unsupported_version")
        self.assertEqual(checks["node"]["observed_version"], "9.99.0")
        self.binary("node", "print('v22.0.0')", ["--version"])
        _, checks = self.doctor(0)
        self.assertEqual(checks["node"]["status"], "pass")

    def test_project_content_path_shadows_and_agent_executables_are_not_run(self):
        marker = self.project / "unexpected-execution"
        body = f"with open({str(marker)!r}, 'w') as handle: handle.write('ran')\nprint('v22.0.0')"
        product_node = self.binary("node", body, directory=self.project)
        shadows = self.work / "links"
        shadows.mkdir()
        (shadows / "node").symlink_to(product_node)
        self.binary("claude", body)
        executable = self.project / "hook shell"
        executable.write_text("throw new Error('unsafe')", encoding="utf-8")
        self.env.update(PATH=f":.:{self.project}:{shadows}:{self.bin}", NODE_OPTIONS=f"--require={executable}",
                        GIT_DIR=str(self.project / ".git"), HOME=str(self.project), BASH_ENV=str(executable))
        (self.project / ".git").write_text(f"gitdir: {SENSITIVE}", encoding="utf-8")
        (self.project / ".env").write_text(SENSITIVE, encoding="utf-8")
        (self.project / ".env.example").write_text(SENSITIVE, encoding="utf-8")
        (self.project / "package.json").write_text('{"scripts":{"test":"run-unexpected-code"}}', encoding="utf-8")
        self.binary("node", """
            assert os.getcwd() == '/'
            assert 'NODE_OPTIONS' not in os.environ
            assert 'HOME' not in os.environ
            assert sys.stdin.read() == ''
            print('v22.5.0')
            """, ["--version"])
        self.binary("git", "assert 'GIT_DIR' not in os.environ; print('git version 2.39.3')", ["--version"])
        result = self.cli(["doctor", "--project", ".", "--agent", "claude", "--format", "json"], 0, cwd=self.project)
        checks = {check["id"]: check for check in json.loads(result.stdout)["checks"]}
        for name in (".git", "package.json", ".env.example"):
            self.assertEqual(checks[name]["status"], "observed")
        self.assertEqual(checks["node"]["observed_version"], "22.5.0")
        self.assertEqual(checks["agent_cli"]["status"], "pass")
        self.assertEqual(checks["agent_runtime"]["status"], "not_checked")
        self.assertFalse(marker.exists())
        _, checks = self.doctor(1, "--agent", "codex")
        self.assertEqual(checks["agent_cli"]["status"], "blocked")

    def test_invalid_usage_and_product_targets_are_safe(self):
        secret_file = self.work / SENSITIVE
        secret_file.write_text("file", encoding="utf-8")
        for args, code in (
            (["doctor"], "arguments"),
            ([SENSITIVE], "arguments"),
            (["doctor", "--project", self.project, f"--{SENSITIVE}"], "arguments"),
            (["doctor", "--project", self.project, "--agent", SENSITIVE], "arguments"),
            (["doctor", "--project", secret_file], "project"),
            (["doctor", "--project", secret_file / "missing"], "project"),
            (["doctor", "--project", ROOT], "project"),
        ):
            with self.subTest(code=code, args=args):
                result = self.cli([*args, "--format=json"], 2)
                self.assertEqual(result.stderr, "")
                self.assertEqual(json.loads(result.stdout)["error"]["code"], code)
        result = self.cli(["doctor", "--project", self.project, "--format", SENSITIVE], 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("Invalid command or options.", result.stderr)
        self.assertIn("--project", self.cli(["--help"], 0).stdout)

    def test_input_schemas_fail_closed_and_accept_declared_policy(self):
        recipe = {"schema_version": 1, "id": "web-product", "minimum_versions": {"git": "2.39.0", "node": "24.0.0"}}
        _, checks = self.doctor(1, "--recipe", self.json_input("raised.json", recipe))
        self.assertEqual(checks["node"]["minimum_version"], "24.0.0")
        capabilities = {"schema_version": 1, "interface": "github_connector", "operations": {}}
        examples = (
            ("recipe", {**recipe, "schema_version": 2}),
            ("recipe", {**recipe, "schema_version": True}),
            ("recipe", {**recipe, "id": SENSITIVE}),
            ("recipe", {**recipe, "command": SENSITIVE}),
            ("recipe", {**recipe, "minimum_versions": {"git": "2.39.0", "node": "latest"}}),
            ("capabilities", {**capabilities, "schema_version": 2}),
            ("capabilities", {**capabilities, "interface": "github_cli"}),
            ("capabilities", {**capabilities, "operations": {"create_repository": "verified"}}),
            ("capabilities", {**capabilities, "operations": {SENSITIVE: "available"}}),
            ("capabilities", {**capabilities, "checked_on": "2000-01-01"}),
        )
        for option, data in examples:
            with self.subTest(option=option, data=data):
                report, _ = self.doctor(2, f"--{option}", self.json_input("invalid.json", data))
                self.assertEqual(report["error"]["code"], option)

    def test_malformed_unsafe_or_oversized_input_files(self):
        path = self.work / "untrusted.json"
        for content in (f"{{\"{SENSITIVE}\": partly typed", '{"schema_version": 1, "schema_version": 1}',
                        '{"schema_version": NaN}', " " * 17_000, "[" * 1500 + "]" * 1500):
            path.write_text(content, encoding="utf-8")
            for flag in ("recipe", "capabilities"):
                with self.subTest(flag=flag, length=len(content)):
                    report, _ = self.doctor(2, f"--{flag}", path)
                    self.assertEqual(report["error"]["code"], flag)
        unsafe = self.project / ".env"
        unsafe.write_text((ROOT / "recipes" / "web-product.json").read_text(encoding="utf-8"), encoding="utf-8")
        link = self.work / "link.json"
        link.symlink_to(unsafe)
        pipe = self.work / "pipe.json"
        os.mkfifo(pipe)
        for bad_path in (unsafe, link, pipe, self.work / "missing.json"):
            self.doctor(2, "--recipe", bad_path)

    def test_capabilities_are_declarations_and_do_not_probe(self):
        self.env["GITHUB_TOKEN"] = SENSITIVE
        self.simulated_github()
        _, checks = self.doctor(0, "--capabilities", SAMPLE_CAPABILITIES)
        self.assertEqual(checks["read_repository_metadata"]["declaration"], "available")
        self.assertEqual(checks["create_repository"]["status"], "declared")
        self.assertEqual(checks["create_repository"]["declaration"], "unavailable")
        self.assertIn("authorized interface", checks["create_repository"]["next_action"])
        self.assertEqual(checks["push_existing_repository"]["status"], "unverified")
        self.assertFalse(self.calls.exists())

    def test_github_probe_requires_opt_in_and_a_plain_repository_target(self):
        self.env["GH_TOKEN"] = SENSITIVE
        self.simulated_github()
        for flags in (("--github-repo", TARGET), ("--probe-github",)):
            report, _ = self.doctor(2, *flags)
            self.assertEqual(report["error"]["code"], "probe_opt_in")
        for value in (f"https://{SENSITIVE}@example.com/a/b", "owner/..", "owner/a%2Fb", "owner//repo", "owner/repo?x=y",
                      "owner/repo\nother", "owner/repo#x", "owner/-repo/extra", "-owner/repo", "a" * 40 + "/repo"):
            with self.subTest(value=value):
                report, _ = self.doctor(2, "--probe-github", f"--github-repo={value}")
                self.assertEqual(report["error"]["code"], "github_repo")
        self.assertFalse(self.calls.exists())

    def test_github_checkout_configuration_cannot_choose_scope(self):
        self.env.update(GITHUB_TOKEN=SENSITIVE, GH_CONFIG_DIR=str(self.project), GH_HOST="other.example",
                        GH_REPO="other/target", GH_DEBUG="api", HTTPS_PROXY="https://other.example")
        (self.project / "hosts.yml").write_text(SENSITIVE, encoding="utf-8")
        self.simulated_github()
        report, checks = self.probe(0, "--capabilities", SAMPLE_CAPABILITIES)
        self.assertEqual(report["scope"], "local_setup_and_github_read_access")
        self.assertEqual(checks["github_account"]["login"], ACCOUNT)
        self.assertEqual(checks["github_repository_read"]["repository"], TARGET)
        self.assertEqual(checks["github_repository_push"]["status"], "reported")
        self.assertEqual(checks["github_repository_push"]["permission"], "allowed")
        self.assertEqual(checks["push_existing_repository"]["status"], "unverified")
        self.assertEqual(checks["create_repository"]["status"], "declared")
        self.assertEqual(checks["delivery_evidence"]["status"], "not_checked")
        self.assertEqual(self.calls.read_text(encoding="utf-8").splitlines(), ["user", f"repos/{TARGET}"])
        self.assertEqual(list(self.work.glob("pm-doctor-gh-*")), [])

    def test_probe_refuses_temporary_config_in_product(self):
        self.env.update(GH_TOKEN=SENSITIVE, TMPDIR=str(self.project))
        self.simulated_github()
        _, checks = self.probe(1)
        self.assertEqual(checks["github_account"]["reason"], "probe_environment_error")
        self.assertFalse(self.calls.exists())
        self.assertEqual(list(self.project.iterdir()), [])

    def test_github_missing_tool_missing_auth_and_identity_failure(self):
        _, checks = self.probe(1)
        self.assertEqual(checks["github_account"]["reason"], "missing_tool")
        self.simulated_github()
        _, checks = self.probe(1)
        self.assertEqual(checks["github_account"]["reason"], "missing_environment_auth")
        self.assertFalse(self.calls.exists())
        self.env["GH_TOKEN"] = SENSITIVE
        for body, reason in (
            (f"print({SENSITIVE!r}); print({SENSITIVE!r}, file=sys.stderr); sys.exit(1)", "failed"),
            (f"print(json.dumps({{'login': {SENSITIVE!r}}}))", "unexpected_output"),
            (f"print(json.dumps({{'login': {SENSITIVE + '/extra'!r}}}))", "unexpected_output"),
        ):
            self.simulated_github(user_code=body)
            _, checks = self.probe(1)
            self.assertEqual(checks["github_account"]["reason"], reason)
            self.assertEqual(checks["github_repository_read"]["status"], "unverified")
            self.assertEqual(checks["github_repository_push"]["status"], "unverified")
        self.assertEqual(self.calls.read_text(encoding="utf-8").splitlines(), ["user"] * 3)

    def test_github_account_can_pass_while_repository_access_is_unverified(self):
        self.env["GH_TOKEN"] = SENSITIVE
        for body, reason in (
            (f"print({SENSITIVE!r}); sys.exit(1)", "failed"),
            (f"print(json.dumps({{'full_name': 'another/private', 'other': {SENSITIVE!r}}}))", "unexpected_output"),
            (f"print({SENSITIVE!r})", "unexpected_output"),
        ):
            self.simulated_github(repo_code=body)
            _, checks = self.probe(1)
            self.assertEqual(checks["github_account"]["status"], "pass")
            self.assertEqual(checks["github_repository_read"]["reason"], reason)
            self.assertEqual(checks["github_repository_push"]["status"], "unverified")

    def test_read_access_with_denied_or_unknown_push_permission(self):
        self.env["GH_TOKEN"] = SENSITIVE
        for permissions in ({"push": False}, {"push": "true"}, {"push": 1}, {}):
            body = f"print(json.dumps({{'full_name': {TARGET!r}, 'permissions': {permissions!r}}}))"
            self.simulated_github(repo_code=body)
            _, checks = self.probe(0)
            self.assertEqual(checks["github_repository_read"]["status"], "pass")
            expected = "reported" if permissions.get("push") is False else "unverified"
            self.assertEqual(checks["github_repository_push"]["status"], expected)
            if expected == "reported":
                self.assertEqual(checks["github_repository_push"]["permission"], "denied")

    def test_version_timeout_failure_and_output_limit_are_safe(self):
        self.binary("node", f"print({SENSITIVE!r}, flush=True); time.sleep(60)", ["--version"])
        _, checks = self.doctor(1)
        self.assertEqual(checks["node"]["reason"], "timeout")
        for body, reason in (
            (f"print({SENSITIVE!r}); print({SENSITIVE!r}, file=sys.stderr); sys.exit(2)", "failed"),
            (f"print({SENSITIVE!r} * 1024)", "unexpected_output"),
            (f"print('v22.0.0'); print({SENSITIVE!r})", "unexpected_output"),
        ):
            self.binary("node", body, ["--version"])
            _, checks = self.doctor(1)
            self.assertEqual(checks["node"]["reason"], reason)
            self.assertNotIn("observed_version", checks["node"])


if __name__ == "__main__":
    unittest.main()

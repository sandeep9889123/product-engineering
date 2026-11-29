# Start a web product

The toolkit checkout contains the checker and skill packs. Keep the product code and its evidence in a separate product directory. For a new product, create the product directory first. For an existing product, use its root directory.

## 1. Check local setup

Run these commands from the toolkit checkout with Python 3.9 or later. The relative path assumes the product directory is beside the toolkit checkout. Use `--project .` only if the shell is in the product directory and you invoke `pm.py` by its path in the toolkit.

```sh
python3 -I -B tools/pm.py doctor --project "../My web product"
python3 -I -B tools/pm.py doctor --project "../My web product" --format json
```

The [web-product recipe](../recipes/web-product.json) sets Git 2.39.0 and Node 22.0.0 as its minimums. These versions are this recipe's support policy. Check the requirements of your chosen stack separately. `.git`, `package.json` and `.env.example` are optional markers. Their presence says nothing about their contents or behavior.

Add `--agent claude` or `--agent codex` to require that executable on `PATH`. This confirms presence. Agent version, sign-in, installed packs, sandbox and model execution remain unchecked.

The default check performs no network requests or writes. It checks file presence and runs only `git --version` and `node --version` with a minimal environment from outside the product. It ignores relative `PATH` entries and tools resolved inside the product. Use installed tools from a trusted `PATH`. A shim that needs your shell or project environment may be unverified. The checker does not load `.env` values, read Git remotes, run package scripts or initialize repositories.

## 2. Check access to an existing GitHub repository if needed

Pass both flags to opt in and substitute your repository's `OWNER/NAME`. The probe uses an installed `gh` and an existing `GH_TOKEN` or `GITHUB_TOKEN` in the environment. Supply the credential through your normal secret-handling mechanism.

```sh
python3 -I -B tools/pm.py doctor --project "../My web product" \
  --probe-github --github-repo example-owner/example-repo --format json
```

The GitHub CLI sends two bounded GET requests to GitHub.com for authenticated identity and repository metadata. The second request runs after identity is verified. The probe uses a temporary clean configuration directory outside the product, with prompts, telemetry and update checks disabled. Stored `gh` logins, Enterprise hosts, and proxy or custom CA settings from your shell are outside this probe's supported scope. The report returns the validated account login and target name. It suppresses raw subprocess output and credentials. [GitHub CLI API command and environment](https://cli.github.com/manual/gh_api).

A verified account can still have unverified access to the requested repository. A repository response can report general push permission. That flag leaves branch rules, token write scope and individual actions unverified. The probe performs no pushes or repository creation.

To record which actions a GitHub connector says it offers, pass `--capabilities recipes/examples/github-connector-capabilities.json`. This sample is illustrative and makes no claims about your connector. A declaration can be stale. Neither a manifest nor successful `gh` calls verify whether a connector is installed, connected or able to perform an operation. If the connector declaration shows creation as unavailable and you need a new repository, use an authorized interface that offers creation, then rerun against the chosen `OWNER/NAME`.

## Read the report

| Exit | Status | Meaning |
| --- | --- | --- |
| `0` | `ready` | All required checks passed in the reported scope. `--help` also exits `0`. |
| `1` | `blocked` | A required local tool was absent, outside the recipe's version support or unverified, or the requested probe could not verify account identity and repository read access. |
| `2` | `invalid_input` | Fix the command, product path, host, recipe or capability manifest. |

`local_setup` covers the selected directory, recipe versions and an agent executable if requested. `local_setup_and_github_read_access` additionally requires GitHub CLI identity and read access to the explicit repository. Optional markers, connector declarations and the general push flag do not change the exit status. Agent runtime and product delivery evidence, including tests, release review and deployment, remain `not_checked` regardless of exit status.

The version 1 JSON report has `schema_version`, `scope`, `recipe`, `status`, `exit_code` and `checks`. A check has `id`, `scope`, `status` and `message`. Some checks include `reason`, `next_action` or typed metadata such as `observed_version` or `permission`. Treat `pass` as observed within the check's scope, `reported` as provider metadata, and `declared` as a manifest claim. `unverified` represents missing or inconclusive evidence. `absent` and `observed` describe optional markers. On exit `2`, `scope` and `recipe` are `null`, `checks` is empty, and `error` has a `code` and a safe `message`. Use `--format json` or `--format=json` for structured errors. `--help` prints human-readable usage.

### Recipe and capability JSON

Both inputs must be readable UTF-8 `.json` regular files of at most 16 KiB. Duplicate keys, unknown fields and unsupported schema versions are errors. The checker accepts data fields only.

- `--recipe` accepts the shape of the [bundled recipe](../recipes/web-product.json). The fields are `schema_version` (`1`), `id` (`web-product`) and `minimum_versions`. The latter requires both `git` and `node` stable `MAJOR.MINOR.PATCH` strings. A custom file changes the declared version floors used in that run.
- `--capabilities` accepts the shape of the [example manifest](../recipes/examples/github-connector-capabilities.json). The fields are `schema_version` (`1`), `interface` (`github_connector`) and `operations`. The allowed operation keys are `read_repository_metadata`, `push_existing_repository` and `create_repository`. Values can be `available`, `unavailable` or `unknown`. An omitted operation and an `unknown` value both report `unverified`.

### Verification scope

| Combination | Evidence |
| --- | --- |
| Linux, Python 3.12, installed Git and Node | Local smoke against an empty product directory. |
| Linux, fake Git, Node, agent executables and `gh` | End-to-end CLI tests cover readiness, failure and redaction. Simulated responses exercise the GitHub parser. |
| Ubuntu 24.04 and Intel macOS 15, Python 3.9 | CI is configured to run the simulated CLI suite on both. macOS live-tool behavior is unverified. |
| Claude Code and Codex runtime, GitHub CLI live authentication, GitHub connector and cloud providers | Unverified by the feature tests. |

Run the simulated suite with `python3 -B tools/test_pm.py`. Native Windows is outside the checker scope.

## 3. Start the product workflow

Install the packs you need from the toolkit's [installation instructions](../README.md#install-pm-evidence). Open the agent in your product directory. Bring the scope from `doctor` and any blocked or unverified checks relevant to the next step.

| Where you are | Pack and entry point |
| --- | --- |
| New idea, change, bug or release | In `product`, run `/product:start-here` in Claude Code or `$product:start-here` in Codex. Bring what exists, what changed and the decision you need to make. |
| Research, requirements, measurement or results | In `pm-evidence`, start at the workflow matching the evidence you have. The [usage guide](../pm-evidence/README.md) lists the four commands and their inputs. |
| Accepted scope and a web product to build | Ask the agent to apply `app-lifecycle` from `app-stack`. Bring the accepted scope and any confirmed provider and environment constraints. |
| Implementation ready to review | In `ai-shipping`, run `/ai-shipping:ship-check` or `$ai-shipping:ship-check` to prepare a shipping packet. Apply the repository's test and release gates before deployment. |

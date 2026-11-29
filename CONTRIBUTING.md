# Contributing

PM Evidence contributions are welcome as small, reviewable changes. Include the stage and example or check your change affects. Keep skill folders self-contained. Follow the repository's [skill contribution rules](AGENTS.md) and review prior proposals before adding scope. [Rejected and deferred proposals](rejected.md).

## Changes and validation

1. Add evidence for the rule or behavior you are proposing. Mark invented examples `synthetic` and keep real research anonymized and authorized for sharing. Preserve contrary evidence in examples that make interpretive claims.
2. Update any affected template, worked artifact and schema description together. For validator behavior, include a fixture or test that exercises the real entry point and its rejection case.
3. Run the offline tests and repository validator from the root. Strict validation also requires Node, PyYAML and the Claude Code CLI. The upstream private-name list belongs to upstream, and its checks are unavailable when the list is absent.

```sh
python3 -B tools/test_pm.py
python3 -B pm-evidence/eval/test_check.py
VALIDATE_STRICT=1 python3 -B tools/validate.py
```

The original license and existing author credits travel with inherited code and examples. [Upstream provenance](docs/upstream.md).

## AI attribution

This fork's PM Evidence enhancement was built with Codex assistance. The inherited commit history preserves Claude contributions. Shared Claude Code settings configure a co-author trailer for future commits Claude contributes to and a note for PRs it assists. Attribute a tool contribution in the commit or PR where it occurred. Preserve the upstream trailers as written. [Claude Code attribution settings](https://code.claude.com/docs/en/settings-reference#attribution).

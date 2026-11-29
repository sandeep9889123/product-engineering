# Product Engineering + PM Evidence

42 agent skills in seven packs. This fork retains the 38 skills in Paweł Huryn's Product Engineering toolkit and adds four workflows that connect product decisions to evidence.

| Workflow | What it produces |
| --- | --- |
| `research-to-opportunity` | Source-linked opportunities with counterevidence and discovery gaps |
| `opportunity-to-prd` | Requirements and acceptance criteria linked to the opportunity and scope decision |
| `prd-to-measurement` | Primary and guardrail metrics with populations, denominators, windows and thresholds |
| `review-outcomes` | Source-backed comparisons, guardrail status, limitations and a draft for the decision owner |

## Check your product setup

From the toolkit checkout, point `doctor` at a separate, existing product directory. An empty directory works for a new product.

```sh
python3 -I -B tools/pm.py doctor --project "../My web product"
```

The setup check runs offline by default and reports the Git and Node versions for the web-product recipe. The starting guide explains JSON output, the opt-in GitHub read probe and which packs to use after setup. [Start a product](docs/getting-started.md).

## Run the synthetic demo

From the repository root, with Python 3.9 or later:

```sh
python3 pm-evidence/eval/check.py \
  --evidence pm-evidence/examples/onboarding/evidence.json \
  pm-evidence/examples/onboarding/opportunities.json \
  pm-evidence/examples/onboarding/requirements.json \
  pm-evidence/examples/onboarding/measurements.json \
  pm-evidence/examples/onboarding/outcomes.json
```

The checker runs offline with the Python standard library. No model account or API key is needed. The worked example follows a workspace setup handoff from three synthetic interviews to a follow-up where the primary metric meets its target and the support guardrail misses. [Read the example](pm-evidence/examples/onboarding/README.md).

The checker verifies references, exact excerpts, counts and comparison arithmetic against the supplied ledger. A PM still needs to judge whether the evidence supports the interpretation and the comparison answers the decision question. [Artifact schema, evaluator and human review rubric](pm-evidence/eval/README.md).

## Install PM Evidence

### Claude Code

```sh
claude plugin marketplace add sandeep9889123/product-engineering
claude plugin install pm-evidence@pm-evidence-toolkit
```

Run `/reload-plugins` after installing if the skills are missing in the current session.

### Codex

```sh
codex plugin marketplace add sandeep9889123/product-engineering
codex plugin add pm-evidence@pm-evidence-toolkit
```

Open a new session after installing. [Codex CLI reference](https://learn.chatgpt.com/docs/developer-commands?surface=cli).

<details>
<summary>Install the six inherited packs</summary>

Run the marketplace add for your agent first. Install any packs you need. The fork's inherited packs use the original skill names. Enable one copy of each pack per agent when you also use upstream.

```sh
# Claude Code
for pack in product ai-shipping agent-teams agent-harness app-stack work-humanizer; do
  claude plugin install "$pack@pm-evidence-toolkit"
done

# Codex
for pack in product ai-shipping agent-teams agent-harness app-stack work-humanizer; do
  codex plugin add "$pack@pm-evidence-toolkit"
done
```

</details>

For agents that read `SKILL.md` folders, run `npx skills add sandeep9889123/product-engineering` and select the skills you want, or copy a complete skill folder into your agent's skills directory. [PM Evidence usage](pm-evidence/README.md).

## Skill inventory

- [pm-evidence](pm-evidence/README.md) · `opportunity-to-prd`, `prd-to-measurement`, `research-to-opportunity`, `review-outcomes`
- [product](product/README.md) · `beachhead-segment`, `competitor-analysis`, `growth-loops`, `market-segments`, `propose`, `start-here`, `value-curve`, `value-proposition`
- [ai-shipping](ai-shipping/README.md) · `code-review`, `derive-tests`, `document-app`, `independent-review`, `intended-vs-implemented`, `release-gate`, `ship-check`, `shipping-artifacts`, `static-audit`, `test-harness`
- [agent-teams](agent-teams/README.md) · `delegation`
- [agent-harness](agent-harness/README.md) · `agent-instructions`, `flight-deck`, `guardrail-hooks`, `handover`, `retro`, `windows-agent-shell`
- [app-stack](app-stack/README.md) · `app-lifecycle`, `clerk-production`, `embedded-agents`, `environments`, `legal-pages`, `mcp-server`, `product-analytics`, `saas-authorization`, `supabase-production`, `transactional-email`, `ui-design`, `uptime-monitoring`
- [work-humanizer](work-humanizer/README.md) · `work-humanizer`

## Project notes

- [Portfolio case study](docs/case-study.md)
- [Product and evaluation decisions](docs/product-decisions.md)
- [Upstream provenance and original README](docs/upstream.md)
- [Contributing and AI attribution](CONTRIBUTING.md)
- [MIT license](LICENSE.md) and [PM Evidence additions notice](NOTICE.md)

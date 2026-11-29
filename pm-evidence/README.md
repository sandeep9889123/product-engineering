# PM Evidence

Four workflows for PMs who want a reviewer to follow the chain from a research excerpt to a product requirement and the metric used to evaluate it. Start at the stage where you have inputs. Each skill folder includes its own examples.

| Workflow | Claude Code | Codex | Bring |
| --- | --- | --- | --- |
| `research-to-opportunity` | `/pm-evidence:research-to-opportunity` | `$pm-evidence:research-to-opportunity` | Research sources, target segment and discovery question |
| `opportunity-to-prd` | `/pm-evidence:opportunity-to-prd` | `$pm-evidence:opportunity-to-prd` | Opportunity, source excerpts, constraints and any recorded scope decision |
| `prd-to-measurement` | `/pm-evidence:prd-to-measurement` | `$pm-evidence:prd-to-measurement` | Requirements, target population and available instrumentation |
| `review-outcomes` | `/pm-evidence:review-outcomes` | `$pm-evidence:review-outcomes` | Measurement plan, count exports and relevant context |

When you install a skill by copying its folder, use the short name, for example `/research-to-opportunity` or `$research-to-opportunity`. The four workflows start when you invoke them. You can supply earlier artifacts prepared by a person or any other tool. Keep sources and artifact IDs stable when handing work across stages.

## Use it on a project

1. Bring excerpts you can share with your agent and keep source locators where reviewers can access them. The synthetic sample shows how to assign IDs and record links. Replace its content with your own evidence.
2. Ask for a readable draft and the companion JSON. Review sampling, contradictory evidence, scope and metric definitions before treating these as project decisions.
3. To check a chain in a repository checkout, run `python3 pm-evidence/eval/check.py --evidence PATH_TO_LEDGER PATH_TO_ARTIFACTS...` with the ledger and all referenced stages. Pass individual file paths in place of the uppercase placeholders. Start with the [worked example](examples/onboarding/README.md), then follow the [schema and evaluation instructions](eval/README.md).

The offline checker is optional when using a copied skill folder. It comes with the repository and can run independently of any agent.

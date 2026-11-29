# Product decisions

The extension targets a specific review task. Given a requirement or metric, a product manager can see the problem it addresses, which sources informed it and what remains uncertain. The first release tests that workflow on synthetic records.

| Choice | Reason | Revisit when |
| --- | --- | --- |
| Add one pack and retain the six upstream packs | PMs can install the evidence workflow by itself. Existing users keep access to the original toolkit and its history. | A repeated handoff needs a direct integration with an inherited workflow. |
| Invoke all four workflows by name | The owner picks the stage and supplies its inputs. Scope and outcome decisions stay with the person who owns them. | Users regularly miss a stage they intend to run. |
| Give each stage a readable draft and a small JSON companion | A PM can review the narrative and a local program can check IDs, quotes, counts and defined comparisons. | Maintaining both versions creates recurring discrepancies in use. |
| Submit a frozen evidence ledger to the checker | The checker can compare a draft to a reference supplied independently of its generation. | Real projects need direct adapters with authorized, durable source access. |
| Start with before-and-after rate comparisons and explicit insufficient-data states | A portable baseline can check cohort windows, numerators, denominators and guardrails with the standard library. | Repeated cases need randomized arms, count metrics, uncertainty intervals or partial cohorts. |
| Run deterministic evaluation in CI and document a separate PM rubric | File contracts and arithmetic can run on each change. Relevance, counterevidence and launch reasoning need human judgment. | A held-out dataset and independent reviewers are available for a controlled comparison. |

The first release covers source-backed artifacts and a local checker. It does not contact users, ingest production data, retrieve documents, execute analysis queries or take rollout actions. [Evaluation scope and comparison protocol](../pm-evidence/eval/README.md).

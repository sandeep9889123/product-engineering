# Portfolio case study: PM Evidence

## Problem and hypothesis

An AI-assisted draft can read convincingly while the evidence behind a requirement or metric disappears between documents. The PM reviewing the result then has to reconstruct the chain across interviews, scope notes and exports. This is the problem the extension is designed to address. Its proposed outcome is a faster, more reliable trace from a decision input back to its source. That outcome has yet to be measured with users.

## What was built

The PM Evidence extension adds four user-invoked workflows to Paweł Huryn's Product Engineering toolkit. Stable IDs carry research snapshots into opportunity drafts, scoped PRDs, metric definitions and descriptive reviews. Each workflow includes a self-contained example. A local evaluator checks references, quote membership, exact counts, rate calculations and threshold results against the supplied JSON. A separate rubric asks reviewers to judge context and decision usefulness. [Workflow pack](../pm-evidence/README.md) · [Evaluator](../pm-evidence/eval/README.md).

## What the example demonstrates

A synthetic SaaS team investigates workspace setup. Two admins who delegated a step reported handoff trouble. One solo admin finished unaided. The example narrows the opportunity to delegated setup, records a pilot decision to expose a next-step link to authorized teammates, and carries the same IDs into two metric definitions. In the synthetic follow-up, completion was 58/120 (48.33%) against a 45% threshold. Support contacts were 18/120 (15%) against a 12% guardrail. The before-and-after design and a simultaneous welcome email change leave the link's contribution unresolved. [Worked example](../pm-evidence/examples/onboarding/README.md).

The checked-in demo produces a passing JSON report. Two deliberately invalid fixtures produce failing reports. One invents a quote and source ID. The other changes a count, presents an observational result as causal and omits a planned guardrail. These are checks of the implementation on synthetic artifacts. [Reproduce the checks](../pm-evidence/eval/README.md).

## Trade-offs and open validation

JSON gives exact links and arithmetic a stable format for CI. The reviewer still needs the underlying research and comparable cohorts. A correct excerpt can be irrelevant to a claim, and a verified export can omit a relevant segment.

The next validation question is whether an independent PM can recover the supporting and contradicting evidence more accurately within a fixed review budget. The evaluation protocol controls source inputs, model versions and settings, then records machine checks and blind PM scores. There are no measured time savings, adoption figures or model performance claims for this release. The fork enhancement was built with Codex assistance. [Comparison protocol](../pm-evidence/eval/README.md#reproducible-baseline-comparison) · [Upstream credits](upstream.md).

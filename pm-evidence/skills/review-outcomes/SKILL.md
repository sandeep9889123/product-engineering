---
name: review-outcomes
description: "Compare follow-up evidence with a measurement plan, trace metrics back to requirements, surface broken guardrails and prepare a human outcome review. Start by name only."
argument-hint: "<measurement plan, baseline and follow-up exports and related feedback>"
disable-model-invocation: true
---

# Review outcomes against a measurement plan

**Read the original metric definitions before interpreting the results.** Match the `M-` ID, data source, eligible population, denominator and exclusive date windows. Verify equal reporting spans and check that follow-up units have matured. Keep changes to instrumentation, cohorts and rollout scope visible. If the definition or population changed, investigate the break before presenting a comparison.

## Read every planned metric

**Report the counts and show when the available data is insufficient.** Keep a row for every primary and guardrail metric. For observed rates, cite the export ID and show numerator, denominator, percentage and threshold result. Consider whether the available sample supports the intended decision. Record missing or zero-denominator exports as `insufficient` and say what would unblock the check.

Example: “Setup completion rose from 40/100 to 58/120. Support contact reached 18/120 and exceeded its 12% guardrail. Cohort differences and a concurrent email change limit interpretation.”

## Prepare the decision

**Keep the interpretation proportional to the comparison design.** Before-and-after evidence describes what happened. Preserve competing explanations, any qualitative signal that challenges the apparent result, and one observation that would distinguish them. Treat a violated guardrail and an uncertain estimate as decision inputs for the owner.

**Deliver the review as a draft with a next checkpoint.** Give the owner options and review conditions without declaring their decision. Use `templates/outcomes.json` for the comparison and `templates/evidence.json` for ledger export entries. For randomized or non-rate results, add a separate readable analysis with the assignment design and uncertainty.

## How you can tell it worked

A reviewer can recalculate each reported rate from its export and see every planned guardrail, the limits of the comparison and the proposed next checkpoint.

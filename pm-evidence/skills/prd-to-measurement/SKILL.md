---
name: prd-to-measurement
description: "Turn PRD requirements into a measurement plan with metric definitions, denominators, observation windows, guardrails, and instrumentation checks. Start by name only."
argument-hint: "<PRD or requirement IDs and existing instrumentation>"
disable-model-invocation: true
---

# Turn a PRD into a measurement plan

**Give each success metric a requirement and a testable definition.** Read the PRD's `R-` requirements, intended outcome, decision question and target population. Pick a primary outcome rate and at least one guardrail for a plausible adverse effect. For each `M-` ID, define a population, unit, numerator, denominator, per-unit observation window, reporting days, data source and owner. Define eligibility and exclusions before counting.

## Plan the comparison

**Record the data you need and the threshold before observing outcomes.** Specify the baseline and follow-up periods, inclusion windows, deduplication rules, minimum usable data and direction of each threshold. Define who proposes and approves the thresholds. Surface any missing instrumentation as a plan item. Capture comparison design and attribution limits in the readable plan.

Example: “Within seven days of signup, count eligible workspaces that complete setup. Divide by all eligible workspaces created in the same reporting window. Count a workspace once and wait until every cohort has had seven days to mature.”

## Verify event and cohort definitions

**Give the data owner a check they can run on real events.** Name the event or query, required properties, identity join, and a sample expected result. Include repeats, internal traffic, missing joins, empty denominators and late-arriving events when relevant. Document what to do if a new event is absent or a baseline definition changes.

**Hand off definitions in a reusable format.** Use `templates/measurements.json` for rate metrics and keep the exact population string with exports. A readable plan can document count metrics, experiment designs and event details separately. Keep each draft threshold visibly pending if the owner has yet to agree.

## How you can tell it worked

A second analyst can reproduce the proposed numerator, denominator and window from the definitions. The owner can see which result would trigger a guardrail review and who will check it.

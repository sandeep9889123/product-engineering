---
name: opportunity-to-prd
description: "Turn a scoped opportunity and its evidence into a reviewable PRD with linked requirements, observable acceptance criteria, scope boundaries and decisions. Start by name only."
argument-hint: "<opportunity or ID, source ledger and constraints>"
disable-model-invocation: true
---

# Turn an opportunity into a PRD

**Start from an opportunity and the product outcome it names.** Read its supporting and contradicting evidence alongside the owner's constraints. An input opportunity has an `O-` ID, segment, statement and evidence limits. If the owner provides a prose opportunity, give it a stable ID and retain the source locator. Identify unproven assumptions and the merits of leaving the current behavior in place before drafting scope.

## Specify the change

**Link every requirement to the user problem it addresses.** Use a stable `R-` ID. For each requirement, state who needs it and what observable behavior changes. Use `acceptance_criteria` for examples with an input, action and expected result, including meaningful boundary cases. Put deferred parts of the workflow in `out_of_scope` and uncertain claims in `assumptions`.

Example: “Given an eligible workspace with an incomplete setup step, when an admin copies a handoff link, the authorized teammate can open that step. A teammate outside the workspace cannot view it.”

## Ask for scope review

**Leave selection with the person who owns scope.** Label proposed scope `proposed`. Mark `selected` only after the owner gives that decision, and attach their exact recorded excerpt with a source of kind `decision`. Give the owner the decision still needed, what could reverse it and how the outcome might be measured.

**Provide a readable PRD and a traceable artifact.** The PRD shows users and problem, evidence limits, goals, non-goals, requirements, acceptance, open decisions and validation questions. Use `templates/requirements.json` to preserve opportunity IDs and any exact supporting excerpts. Record missing evidence visibly and keep it out of factual claims.

## How you can tell it worked

A product reviewer can connect each requirement to its opportunity and an engineer can test each acceptance criterion. The approval state matches the owner's recorded decision.

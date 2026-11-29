# Worked example: a workspace setup handoff

All participants, quotes, records, counts and decisions here are synthetic. Start with the [evidence ledger](evidence.json). It contains the transcripts, a support excerpt, a scope decision and two aggregate exports. Read each artifact in order for the JSON companion to the draft below.

## 1. Research to opportunity

| Evidence | What it contributes |
| --- | --- |
| `S-INT-1`, `S-INT-3` | Two admins who delegated setup described being unable to point a teammate to the next step. |
| `S-INT-2` | One admin completed setup alone. This limits claims about setup friction for all new admins. |
| `S-TICKET-1` | One teammate could not identify who could grant access. Its frequency and cause are open. |

`O-HANDOFF` focuses on first-time admins who delegate setup. `O-ACCESS` records a separate access question with insufficient evidence. The three interviews form a convenience sample, with no estimate of how often either problem occurs. A next research pass would observe the handoff directly, including successful attempts and first-time teammates with and without access. [Opportunities](opportunities.json).

## 2. Opportunity to PRD

`R-HANDOFF` gives the admin a way to copy a link to the next incomplete step. Authorized teammates land on that step. Nonmembers get the usual access denial. If the step is complete or deleted, open the checklist and identify the current step if there is one. Scoped invitations, new notifications and expansion are deferred. The synthetic owner chose this pilot scope in `S-DECISION-1`. A remaining assumption is that the teammate already has the role needed to act. [Requirements and acceptance criteria](requirements.json).

## 3. PRD to measurement

Product analytics owns two workspace-level rates for all new self-serve workspaces, excluding employee and test accounts. Dedupe on `workspace_id` and wait seven days after the last workspace enters each 14-day cohort. Use UTC and a seven-day observation period starting at workspace creation. The target and guardrail are synthetic plan inputs.

| Metric | Numerator | Denominator | Follow-up threshold |
| --- | --- | --- | --- |
| `M-COMPLETE` | Distinct eligible workspaces with all required setup steps complete by day seven | All eligible workspaces created in the cohort with seven full days of follow-up | At least 45% |
| `M-SUPPORT` | Distinct eligible workspaces with an onboarding support ticket by day seven | The same cohort denominator | At most 12% |

Verify before review that duplicate completion events and multiple tickets for one workspace count once. Investigate missing support-to-workspace joins, confirm equivalent tags across exports, and confirm each cohort has matured. Empty denominators or unresolved definition changes make the result insufficient. A 14-day before-and-after comparison is the planned descriptive read. [Measurement plan](measurements.json).

## 4. Review outcomes

Baseline window is August 3–17, 2026. Follow-up is August 24–September 7, 2026. The end date is excluded in each window. Each count below comes from the corresponding export (`S-BASELINE` or `S-FOLLOWUP`).

| Metric | Baseline | Follow-up | Plan result |
| --- | --- | --- | --- |
| Setup completion | 40/100 (40%) | 58/120 (48.33%) | Met the 45% target |
| Onboarding support contact | 9/100 (9%) | 18/120 (15%) | Exceeded the 12% guardrail |

The before-and-after cohorts were not randomized. A welcome email also changed and the aggregate exports lack a delegated-setup segment. The completion result describes an increase in the cohorts, with the contribution of the handoff link unresolved. Support ticket tagging and cohort mix are competing explanations for the guardrail result.

The synthetic owner has two options to review after the support-tag audit and a read of access-related tickets. Keep the pilot restricted while investigating, or pause new exposure if the audited increase appears related to the handoff. Check delegated and solo setup separately and verify email exposure before considering a wider rollout. The sample records no final outcome decision. [Outcomes](outcomes.json).

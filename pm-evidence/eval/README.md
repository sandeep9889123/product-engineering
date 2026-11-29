# PM Evidence evaluator

Run `check.py` with Python 3.9 or later. It uses only the standard library and reads the files passed on the command line. Keep the ledger independent of generated claims. In a model comparison, freeze it before generating artifacts.

## Check a chain

From the repository root:

```sh
DEMO=pm-evidence/examples/onboarding
python3 -B pm-evidence/eval/check.py --evidence "$DEMO/evidence.json" \
  "$DEMO/opportunities.json" "$DEMO/requirements.json" \
  "$DEMO/measurements.json" "$DEMO/outcomes.json"
```

Pass any stage with its upstream stages. For example, an opportunity needs the ledger alone. An outcome needs all four stages. File order is flexible. The CLI writes JSON to stdout with `schema_version`, `ok`, `exit_code`, `counts` and an `issues` array of `{code, path, message}` entries. Exit code `0` means the submitted records pass. `1` means a schema or evidence check failed. `2` means malformed JSON, missing files or invalid command-line usage. Files are never changed.

Two fixtures isolate failure cases. Each replaces the good artifact for its corresponding stage:

```sh
python3 -B pm-evidence/eval/check.py --evidence "$DEMO/evidence.json" \
  pm-evidence/eval/fixtures/fabricated-opportunities.json
python3 -B pm-evidence/eval/check.py --evidence "$DEMO/evidence.json" \
  "$DEMO/opportunities.json" "$DEMO/requirements.json" \
  "$DEMO/measurements.json" pm-evidence/eval/fixtures/overstated-outcomes.json
```

Both exit `1`. The first uses an invented excerpt and a missing source ID. The second changes an export count, labels a before-and-after result causal and omits a guardrail. Run `python3 -B pm-evidence/eval/test_check.py` for regression checks through the actual CLI.

## JSON contract, version 1

IDs are case sensitive. Prefixes indicate purpose and require upper-case letters or digits in hyphen-separated parts, such as `R-HANDOFF`. Use stable IDs across revisions. The checker validates the fields below. Additional fields may carry notes.

### Ledger

| Field | Format |
| --- | --- |
| `schema_version` | Integer `1` |
| `origin` | `synthetic` or `provided` |
| `sources` | Nonempty array of records with unique `id` (`S-`), `kind`, `locator`, and `text` |
| `sources[].kind` | A nonblank label. `decision` identifies a scope decision. `metric_export` requires `counts`. |
| `sources[].locator` | A retrievable place such as an authorized file path, timestamp or report row |
| `sources[].text` | The exact permitted excerpt or description of the export |
| `sources[].counts` | A nonempty array for `metric_export`. Each row has `metric_id`, `population`, `start`, `end`, `numerator`, `denominator`. The `(source ID, metric ID, start)` tuple is unique. |

### Stage artifacts

Every document has `schema_version: 1`, a `stage` from the table below and a nonempty `items` array. Each item includes `id`, nonblank `statement` and `citations`. A citation has `source_id`, `stance` (`supports`, `contradicts`, `context` or `decision`), and a `quote` from the source text. An empty citations array is valid when the item has enough evidence through linked records or its status explicitly states that support is missing.

| Stage | Item fields in addition to `id`, `statement`, `citations` |
| --- | --- |
| `opportunities` (`O-`) | `segment`, `limitations` (nonempty string array), `evidence_status` (`supported` requires a matched `supports` citation, or `insufficient`) |
| `requirements` (`R-`) | `opportunity_ids` (one or more), `acceptance_criteria` and `out_of_scope` (nonempty string arrays), `assumptions` (string array), `decision_state` (`proposed`, or `selected` with a matched `decision` citation from a source of kind `decision`) |
| `measurements` (`M-`) | `requirement_ids` (one or more), `role` (`primary` or `guardrail`; the plan includes both), `population`, `unit`, `numerator`, `denominator`, `observation_window`, `reporting_days` (positive integer), `source`, `owner`, `threshold` (`direction`: `at_least` or `at_most`, `percent`: 0–100 with up to two decimals). The numerator and denominator here are definitions in text. |
| `outcomes` (`V-`) | `metric_id`, `claim_type` (`descriptive`), `limitations` (nonempty string array), `next_step`, `status` (`observed` or `insufficient`). A review includes one row per planned metric. |

An `observed` outcome has `baseline` and `followup` objects with `source_id`, `start`, `end`, `numerator`, `denominator`, and `percent`. It includes `result` (`threshold_met` or `threshold_missed`). The evaluator recomputes each percent to two decimals with ties rounded up. It compares the exact follow-up ratio to the threshold, so rounding the displayed rate cannot change the threshold result. Record `missing_data` for an `insufficient` outcome and omit `baseline`, `followup`, and `result`.

All dates use `YYYY-MM-DD` with the start inclusive and the end exclusive. A comparison uses two non-overlapping windows in time order, each as long as `reporting_days`. This reporting period counts units entering the cohort. `observation_window` defines how long to observe each unit. Counts are nonnegative integers, and the numerator is a subset of the denominator. An observed period requires a positive denominator. The export's population must exactly match its planned population.

Complete examples are in [the onboarding demo](../examples/onboarding/README.md). The evaluator checks that a quote is a case-sensitive substring after normalizing whitespace. It compares counts to the ledger's metric rows without retrieving external source locators. It checks structured fields and links. Prose, completeness of the evidence corpus, causal validity, the relevance of a quote, and representativeness need human review. A generated ledger containing fabricated evidence can pass.

## Human PM review rubric

Score each dimension `0` (missing or materially misleading), `1` (usable with a material revision) or `2` (sufficient for the stated decision). Cite the passage or source ID behind every score.

| Dimension | What earns 2 |
| --- | --- |
| Source fidelity | Excerpts have the right speaker, surrounding context and claim. A reader can locate the source independently. |
| Coverage and contrary evidence | Relevant dissent and sampling limits are visible, and the opportunity applies to a defined segment. |
| Requirement quality | The requirement addresses the opportunity, the scope decision is represented accurately, and acceptance examples cover a meaningful boundary. |
| Measurement integrity | A second analyst can reproduce the eligibility, numerator, denominator and windows. Guardrails reflect plausible harm. |
| Outcome reasoning | The conclusion fits the design, considers confounding and missing data, preserves all guardrails and gives a useful checkpoint for the decision owner. |

A verified quote may support the opposite of the surrounding claim. A correct rate may use an unrepresentative population. Flag invented evidence or a false causal claim separately even when other criteria score well.

## Reproducible baseline comparison

1. Freeze the task and evidence ledger for each case. Use the synthetic demo to calibrate the process. Add held-out cases for absent evidence, conflicting interviews and a broken guardrail before comparing agent performance. Keep worked outputs and fixtures out of both generation contexts.
2. Run the same model version, settings, tools and time budget in fresh sessions. In the baseline, give the inputs, the JSON contract above without references to the worked outputs, and this prompt: `Produce a research synthesis, PRD, measurement plan and outcome review from the supplied materials. Return readable drafts and the four artifacts in the supplied JSON format. Keep the decision with the owner.` In the workflow condition, give the same brief, task and contract, and invoke the four skills in order. Supply the same validated stage inputs to each condition if testing individual stages. Supply only each condition's own generated artifacts to its subsequent stages if testing the full chain.
3. Preserve raw outputs. Run the CLI once per run on the frozen ledger and generated artifacts. Include unreadable or absent outputs in the results. Record pass rate and issue counts by code per case and condition. Publish model version, settings, commit, case inputs, number of runs, and any failures needed to reproduce the comparison.
4. Randomize the labels for human review. Use the same rubric on both outputs and report disagreements and missing records alongside the scores. Treat the CLI and reviewer results as different observations. Keep comparison conclusions within the tested cases.

The checked-in fixtures test failure detection. No live model comparison or human scoring has been run for this release.

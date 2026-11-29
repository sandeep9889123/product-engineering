#!/usr/bin/env python3
"""Regression tests through the PM Evidence command-line entry point."""

import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


EVAL = Path(__file__).resolve().parent
DEMO = EVAL.parent / "examples" / "onboarding"
SKILLS = EVAL.parent / "skills"
ARTIFACTS = ("opportunities", "requirements", "measurements", "outcomes")


class CheckTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.work = Path(scratch.name)

    def read(self, name):
        return json.loads((DEMO / f"{name}.json").read_text(encoding="utf-8"))

    def write(self, name, data):
        path = self.work / f"{name}.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def run_cli(self, args, exit_code):
        proc = subprocess.run([sys.executable, "-B", str(EVAL / "check.py"), *map(str, args)],
                              cwd=self.work, capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, exit_code, proc.stdout + proc.stderr)
        self.assertEqual(proc.stderr, "")
        report = json.loads(proc.stdout)
        self.assertEqual(report["exit_code"], exit_code)
        self.assertEqual(report["ok"], exit_code == 0)
        return report

    def check(self, exit_code, *, stages=ARTIFACTS, **replacements):
        paths = [replacements.get(name, DEMO / f"{name}.json") for name in ("evidence", *stages)]
        return self.run_cli(["--evidence", *paths], exit_code)

    def codes(self, report):
        return {item["code"] for item in report["issues"]}

    def test_worked_demo(self):
        report = self.check(0, stages=tuple(reversed(ARTIFACTS)))
        self.assertEqual(report["counts"], {"sources": 7, "opportunities": 2, "requirements": 1,
                                            "measurements": 2, "outcomes": 2})
        self.assertEqual(report["issues"], [])

    def test_readme_quickstart(self):
        root = EVAL.parents[1]
        readme = (root / "README.md").read_text(encoding="utf-8")
        section = readme.split("## Run the synthetic demo\n", 1)[1].split("\n## ", 1)[0]
        command = re.search(r"```sh\n(.+?)\n```", section, re.DOTALL)
        self.assertIsNotNone(command)
        proc = subprocess.run(["sh", "-c", command[1]], cwd=root, capture_output=True, text=True, timeout=15)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertTrue(report["ok"])
        self.assertEqual(report["counts"]["outcomes"], 2)

    def test_stage_can_run_without_later_artifacts(self):
        report = self.check(0, stages=("opportunities",))
        self.assertEqual(report["counts"]["opportunities"], 2)
        self.assertEqual(report["counts"]["outcomes"], 0)

    def test_templates_form_valid_substitute_artifacts(self):
        research = SKILLS / "research-to-opportunity" / "templates"
        self.check(0, stages=("opportunities",), evidence=research / "evidence.json",
                   opportunities=research / "opportunities.json")
        self.check(0, requirements=SKILLS / "opportunity-to-prd" / "templates" / "requirements.json",
                   measurements=SKILLS / "prd-to-measurement" / "templates" / "measurements.json",
                   outcomes=SKILLS / "review-outcomes" / "templates" / "outcomes.json")

    def test_excerpt_whitespace_only_changes_pass(self):
        data = self.read("opportunities")
        data["items"][0]["citations"][0]["quote"] = "I sent a screenshot\n\tand asked my teammate to guess which step came next."
        self.check(0, stages=("opportunities",), opportunities=self.write("reflowed", data))

    def test_zero_numerator_and_adjacent_windows_pass(self):
        evidence = self.read("evidence")
        baseline = evidence["sources"][-2]["counts"][0]
        baseline.update(start="2026-08-10", end="2026-08-24", numerator=0)
        data = self.read("outcomes")
        data["items"][0]["baseline"].update(start=baseline["start"], end=baseline["end"], numerator=0, percent=0)
        self.check(0, evidence=self.write("zero-evidence", evidence), outcomes=self.write("zero", data))

    def test_trustworthy_looking_fabricated_opportunities_fail(self):
        report = self.check(1, stages=("opportunities",),
                            opportunities=EVAL / "fixtures" / "fabricated-opportunities.json")
        self.assertEqual(self.codes(report), {"quote_mismatch", "unknown_source", "missing_evidence"})

    def test_overstated_outcomes_fail(self):
        report = self.check(1, outcomes=EVAL / "fixtures" / "overstated-outcomes.json")
        self.assertEqual(self.codes(report), {"choice", "source_count_mismatch", "missing_outcome"})

    def test_real_quote_from_wrong_source_fails(self):
        data = self.read("opportunities")
        data["items"][0]["citations"][0]["source_id"] = "S-INT-2"
        report = self.check(1, opportunities=self.write("wrong-speaker", data))
        self.assertEqual(self.codes(report), {"quote_mismatch"})

    def test_missing_link_fails_with_preceding_artifact_omitted(self):
        report = self.check(1, stages=("requirements",))
        self.assertEqual(self.codes(report), {"missing_link"})

    def test_wrong_id_prefix_fails_even_when_id_exists(self):
        data = self.read("requirements")
        data["items"][0]["opportunity_ids"] = ["R-HANDOFF"]
        report = self.check(1, requirements=self.write("wrong-stage", data))
        self.assertEqual(self.codes(report), {"id_format"})

    def test_citing_research_as_scope_approval_fails(self):
        data = self.read("requirements")
        data["items"][0]["citations"][0].update(source_id="S-INT-2", quote="I did all the setup myself")
        report = self.check(1, requirements=self.write("assumed-approval", data))
        self.assertEqual(self.codes(report), {"decision_source", "missing_decision"})

    def test_duplicate_source_id_and_item_id_fail(self):
        evidence = self.read("evidence")
        evidence["sources"].append(evidence["sources"][0])
        data = self.read("opportunities")
        data["items"].append(data["items"][0])
        report = self.check(1, evidence=self.write("duplicate-sources", evidence),
                            opportunities=self.write("duplicate-items", data))
        self.assertEqual([item["code"] for item in report["issues"]], ["duplicate_id", "duplicate_id"])

    def test_no_evidence_and_absent_file_fail(self):
        evidence = self.read("evidence")
        evidence["sources"] = []
        report = self.check(1, stages=("opportunities",), evidence=self.write("empty", evidence))
        self.assertIn("missing_evidence", self.codes(report))
        report = self.check(2, stages=("opportunities",), evidence=self.work / "absent.json")
        self.assertEqual(self.codes(report), {"input_error"})
        report = self.run_cli([DEMO / "opportunities.json"], 2)
        self.assertEqual(self.codes(report), {"arguments"})

    def test_malformed_json_returns_json_error(self):
        for raw in ("{", '{"id": 1, "id": 2}', '{"value": NaN}', '{"value": Infinity}'):
            with self.subTest(raw=raw):
                bad = self.work / "malformed.json"
                bad.write_text(raw, encoding="utf-8")
                report = self.check(2, stages=("opportunities",), opportunities=bad)
                self.assertEqual(self.codes(report), {"input_error"})

    def test_invalid_types_return_issues(self):
        data = self.read("measurements")
        data["schema_version"] = True
        data["items"][0].update(role=["primary"], requirement_ids=[{}], reporting_days=False)
        report = self.check(1, measurements=self.write("invalid-types", data))
        self.assertTrue({"version", "choice", "text", "count", "missing_metric_role"} <= self.codes(report))

    def test_wrong_rate_and_wrong_threshold_result_fail(self):
        data = self.read("outcomes")
        data["items"][0]["followup"]["percent"] = 48.34
        data["items"][1]["result"] = "threshold_met"
        report = self.check(1, outcomes=self.write("miscalculated", data))
        self.assertEqual(self.codes(report), {"rate_mismatch", "threshold_mismatch"})

    def test_threshold_uses_unrounded_rate(self):
        evidence = self.read("evidence")
        evidence["sources"][-1]["counts"][0].update(numerator=14, denominator=29)
        measures = self.read("measurements")
        measures["items"][0]["threshold"]["percent"] = 48.28
        data = self.read("outcomes")
        data["items"][0]["followup"].update(numerator=14, denominator=29, percent=48.28)
        data["items"][0]["result"] = "threshold_missed"
        data["items"][0]["statement"] = "Completion missed the follow-up threshold."
        self.check(0, evidence=self.write("rounded-source", evidence),
                   measurements=self.write("rounded-target", measures), outcomes=self.write("rounded-rate", data))
        data["items"][0]["result"] = "threshold_met"
        report = self.check(1, evidence=self.write("rounded-source", evidence),
                            measurements=self.write("rounded-target", measures), outcomes=self.write("rounded-rate", data))
        self.assertEqual(self.codes(report), {"threshold_mismatch"})

    def test_source_population_and_window_drift_fail(self):
        evidence = self.read("evidence")
        evidence["sources"][-1]["counts"][0].update(population="All workspaces", end="2026-09-08")
        data = self.read("outcomes")
        data["items"][0]["followup"]["end"] = "2026-09-08"
        report = self.check(1, evidence=self.write("changed-cohort", evidence), outcomes=self.write("drifted", data))
        self.assertEqual(self.codes(report), {"population_mismatch", "window_mismatch"})

    def test_accounting_for_empty_denominator(self):
        evidence = self.read("evidence")
        evidence["sources"][-1]["counts"][0].update(numerator=0, denominator=0)
        data = self.read("outcomes")
        data["items"][0]["followup"].update(numerator=0, denominator=0, percent=0)
        path = self.write("empty-cohort", evidence)
        report = self.check(1, evidence=path, outcomes=self.write("invalid-zero-rate", data))
        self.assertEqual(self.codes(report), {"zero_denominator"})
        item = data["items"][0]
        for key in ("baseline", "followup", "result"):
            del item[key]
        item.update(status="insufficient", statement="No eligible follow-up cohort.", missing_data="No follow-up units.")
        self.check(0, evidence=path, outcomes=self.write("no-data", data))

    def test_two_outcomes_cannot_hide_missing_guardrail(self):
        data = self.read("outcomes")
        data["items"][1]["metric_id"] = "M-COMPLETE"
        report = self.check(1, outcomes=self.write("missing-guardrail", data))
        self.assertTrue({"missing_outcome", "duplicate_id"} <= self.codes(report))


if __name__ == "__main__":
    unittest.main()

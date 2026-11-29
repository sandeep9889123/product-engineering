#!/usr/bin/env python3
"""Check PM Evidence artifacts against a local source ledger using Python 3.9+."""

import argparse
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import re
import sys


STAGES = {
    "opportunities": "O",
    "requirements": "R",
    "measurements": "M",
    "outcomes": "V",
}
ID_SUFFIX = r"[A-Z0-9]+(?:-[A-Z0-9]+)*"
STANCES = ("supports", "contradicts", "context", "decision")
HUNDREDTH = Decimal("0.01")


def valid_percent(value):
    return (type(value) in (int, Decimal) and 0 <= value <= 100
            and value == Decimal(value).quantize(HUNDREDTH))


class Audit:
    def __init__(self):
        self.issues = []
        self.counts = {key: 0 for key in ("sources", *STAGES)}
        self.sources = {}
        self.count_rows = {}
        self.items = {stage: {} for stage in STAGES}

    def issue(self, code, path, message):
        self.issues.append({"code": code, "path": path, "message": message})

    def obj(self, value, path):
        if isinstance(value, dict):
            return value
        self.issue("type", path, "Expected an object.")
        return {}

    def text(self, obj, key, path):
        value = obj.get(key)
        if isinstance(value, str) and value.strip():
            return value
        self.issue("text", f"{path}.{key}", "Expected a nonblank string.")
        return None

    def choice(self, obj, key, options, path):
        value = obj.get(key)
        if value in options:
            return value
        self.issue("choice", f"{path}.{key}", "Expected one of: " + ", ".join(options) + ".")
        return None

    def rows(self, obj, key, path, minimum=0):
        value = obj.get(key)
        if isinstance(value, list) and len(value) >= minimum:
            return value
        self.issue("list", f"{path}.{key}", f"Expected a list with at least {minimum} entries.")
        return []

    def text_list(self, obj, key, path, minimum=0):
        for i, item in enumerate(self.rows(obj, key, path, minimum)):
            self.text({"value": item}, "value", f"{path}.{key}[{i}]")

    def record_id(self, obj, key, prefix, path):
        value = self.text(obj, key, path)
        if value is None or re.fullmatch(f"{prefix}-{ID_SUFFIX}", value):
            return value
        self.issue("id_format", f"{path}.{key}", f"Use {prefix}- followed by uppercase letters or digits in hyphen-separated parts.")
        return None

    def register(self, index, key, obj, path):
        if key is None:
            return
        if key in index:
            self.issue("duplicate_id", path, f"Duplicate ID or key {key!r}.")
        else:
            index[key] = obj

    def version(self, obj, path):
        if type(obj.get("schema_version")) is not int or obj["schema_version"] != 1:
            self.issue("version", f"{path}.schema_version", "Expected schema_version 1.")

    def count(self, obj, key, path, minimum):
        value = obj.get(key)
        if type(value) is int and value >= minimum:
            return value
        self.issue("count", f"{path}.{key}", f"Expected an integer of at least {minimum}.")
        return None

    def counts_pair(self, obj, path):
        numerator = self.count(obj, "numerator", path, 0)
        denominator = self.count(obj, "denominator", path, 0)
        if numerator is not None and denominator is not None and numerator > denominator:
            self.issue("count_order", path, "The numerator must be a subset of the denominator.")
        return numerator, denominator

    def percent(self, obj, key, path):
        value = obj.get(key)
        if valid_percent(value):
            return value
        self.issue("percentage", f"{path}.{key}", "Expected a number from 0 to 100 percent with up to two decimal places.")
        return None

    def interval(self, obj, path):
        dates = []
        for key in ("start", "end"):
            value = self.text(obj, key, path)
            try:
                if value is not None and not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                    raise ValueError
                dates.append(date.fromisoformat(value) if value is not None else None)
            except ValueError:
                self.issue("date", f"{path}.{key}", "Expected a calendar date in YYYY-MM-DD format.")
                dates.append(None)
        start, end = dates
        if start is not None and end is not None and start >= end:
            self.issue("date_order", path, "The start must precede the exclusive end.")
        return start, end

    def load_sources(self, ledger, path):
        ledger = self.obj(ledger, path)
        self.version(ledger, path)
        self.choice(ledger, "origin", ("synthetic", "provided"), path)
        for i, data in enumerate(self.rows(ledger, "sources", path, minimum=1)):
            row_path = f"{path}.sources[{i}]"
            source = self.obj(data, row_path)
            source_id = self.record_id(source, "id", "S", row_path)
            kind = self.text(source, "kind", row_path)
            self.text(source, "locator", row_path)
            self.text(source, "text", row_path)
            self.register(self.sources, source_id, source, row_path)
            if kind == "metric_export":
                self.load_counts(source, source_id, row_path)
        self.counts["sources"] = len(self.sources)

    def load_counts(self, source, source_id, path):
        for i, data in enumerate(self.rows(source, "counts", path, minimum=1)):
            row_path = f"{path}.counts[{i}]"
            row = self.obj(data, row_path)
            metric_id = self.record_id(row, "metric_id", "M", row_path)
            self.text(row, "population", row_path)
            self.interval(row, row_path)
            self.counts_pair(row, row_path)
            if source_id and metric_id:
                self.register(self.count_rows, (source_id, metric_id, row.get("start") if isinstance(row.get("start"), str) else None), row, row_path)

    def load_artifact(self, artifact, path):
        artifact = self.obj(artifact, path)
        self.version(artifact, path)
        stage = self.choice(artifact, "stage", tuple(STAGES), path)
        if stage is None:
            return
        for i, data in enumerate(self.rows(artifact, "items", path, minimum=1)):
            row_path = f"{path}.items[{i}]"
            item = self.obj(data, row_path)
            item_id = self.record_id(item, "id", STAGES[stage], row_path)
            self.register(self.items[stage], item_id, (item, row_path), row_path)
        self.counts[stage] = len(self.items[stage])

    def citations(self, item, path):
        matched = set()
        seen = set()
        for i, data in enumerate(self.rows(item, "citations", path)):
            row_path = f"{path}.citations[{i}]"
            citation = self.obj(data, row_path)
            source_id = self.record_id(citation, "source_id", "S", row_path)
            quote = self.text(citation, "quote", row_path)
            stance = self.choice(citation, "stance", STANCES, row_path)
            if source_id is None or quote is None or stance is None:
                continue
            normalized = " ".join(quote.split())
            key = (source_id, normalized, stance)
            if key in seen:
                self.issue("duplicate_citation", row_path, "This quote and stance already cite the same source.")
            seen.add(key)
            source = self.sources.get(source_id)
            if source is None:
                self.issue("unknown_source", row_path, f"No source named {source_id!r} in the ledger.")
            elif not isinstance(source.get("text"), str) or normalized not in " ".join(source["text"].split()):
                self.issue("quote_mismatch", row_path, f"Quote is not an exact excerpt of {source_id!r} after whitespace normalization.")
            elif stance == "decision" and source.get("kind") != "decision":
                self.issue("decision_source", row_path, "Decision citations require a source of kind decision.")
            else:
                matched.add(stance)
        return matched

    def parents(self, item, key, stage, path):
        links = self.rows(item, key, path, minimum=1)
        seen = set()
        for i, value in enumerate(links):
            row_path = f"{path}.{key}[{i}]"
            parent_id = self.record_id({"id": value}, "id", STAGES[stage], row_path)
            if parent_id is None:
                continue
            if parent_id in seen:
                self.issue("duplicate_link", row_path, f"Duplicate link to {parent_id!r}.")
            seen.add(parent_id)
            if parent_id not in self.items[stage]:
                self.issue("missing_link", row_path, f"Supply the {stage} artifact containing {parent_id!r}.")
        return seen

    def opportunity(self, item, path, stances):
        self.text(item, "segment", path)
        self.text_list(item, "limitations", path, minimum=1)
        status = self.choice(item, "evidence_status", ("supported", "insufficient"), path)
        if status == "supported" and "supports" not in stances:
            self.issue("missing_evidence", path, "A supported opportunity needs a verified supporting citation.")

    def requirement(self, item, path, stances):
        self.parents(item, "opportunity_ids", "opportunities", path)
        self.text_list(item, "acceptance_criteria", path, minimum=1)
        self.text_list(item, "out_of_scope", path, minimum=1)
        self.text_list(item, "assumptions", path)
        state = self.choice(item, "decision_state", ("proposed", "selected"), path)
        if state == "selected" and "decision" not in stances:
            self.issue("missing_decision", path, "A selected requirement needs a verified decision citation.")

    def measurement(self, item, path):
        self.parents(item, "requirement_ids", "requirements", path)
        self.choice(item, "role", ("primary", "guardrail"), path)
        for key in ("population", "unit", "numerator", "denominator", "observation_window", "source", "owner"):
            self.text(item, key, path)
        self.count(item, "reporting_days", path, 1)
        threshold_path = f"{path}.threshold"
        threshold = self.obj(item.get("threshold"), threshold_path)
        self.choice(threshold, "direction", ("at_least", "at_most"), threshold_path)
        self.percent(threshold, "percent", threshold_path)

    def period(self, item, key, metric_id, metric, path):
        row_path = f"{path}.{key}"
        row = self.obj(item.get(key), row_path)
        source_id = self.record_id(row, "source_id", "S", row_path)
        start, end = self.interval(row, row_path)
        numerator, denominator = self.counts_pair(row, row_path)
        percent = self.percent(row, "percent", row_path)
        if denominator == 0:
            self.issue("zero_denominator", row_path, "Use an insufficient outcome for a zero denominator.")
        elif numerator is not None and denominator and percent is not None:
            # Round the exact ratio to two decimal places, with halfway values rounded up.
            hundredths = (20_000 * numerator + denominator) // (2 * denominator)
            if percent != Decimal(hundredths).scaleb(-2):
                self.issue("rate_mismatch", row_path, "Percent must equal numerator / denominator x 100 rounded to two places.")
        if source_id is not None and metric_id is not None and start is not None:
            raw = self.count_rows.get((source_id, metric_id, start.isoformat()))
            if raw is None:
                self.issue("missing_metric_source", row_path, "No count row for this source, metric and window start.")
            else:
                for field in ("end", "numerator", "denominator"):
                    if row.get(field) != raw.get(field):
                        self.issue("source_count_mismatch", f"{row_path}.{field}", f"Value differs from {source_id!r}.")
                if metric and raw.get("population") != metric.get("population"):
                    self.issue("population_mismatch", row_path, "The export population differs from the metric plan.")
        if metric and start is not None and end is not None and (end - start).days != metric.get("reporting_days"):
            self.issue("window_mismatch", row_path, "The window length differs from the metric plan.")
        return start, end, numerator, denominator

    def outcome(self, item, path):
        metric_id = self.record_id(item, "metric_id", "M", path)
        metric = self.items["measurements"].get(metric_id)
        if metric_id and metric is None:
            self.issue("missing_link", f"{path}.metric_id", f"Supply the measurements artifact containing {metric_id!r}.")
        plan = metric[0] if metric else None
        self.text_list(item, "limitations", path, minimum=1)
        self.text(item, "next_step", path)
        self.choice(item, "claim_type", ("descriptive",), path)
        status = self.choice(item, "status", ("observed", "insufficient"), path)
        if status == "insufficient":
            self.text(item, "missing_data", path)
            for key in ("baseline", "followup", "result"):
                if key in item:
                    self.issue("unavailable_comparison", f"{path}.{key}", "Omit comparison fields for an insufficient outcome.")
        if status == "observed":
            _, baseline_end, _, _ = self.period(item, "baseline", metric_id, plan, path)
            followup_start, _, numerator, denominator = self.period(item, "followup", metric_id, plan, path)
            if baseline_end is not None and followup_start is not None and baseline_end > followup_start:
                self.issue("window_order", path, "Baseline and followup must occur in order and cannot overlap.")
            result = self.choice(item, "result", ("threshold_met", "threshold_missed"), path)
            threshold = plan.get("threshold") if plan else None
            if isinstance(threshold, dict) and numerator is not None and denominator and result:
                cutoff = threshold.get("percent")
                direction = threshold.get("direction")
                if valid_percent(cutoff) and direction in ("at_least", "at_most"):
                    # Compare the exact ratio, independently of the displayed rounded result.
                    actual = 10_000 * numerator
                    required = int(cutoff * 100) * denominator
                    met = actual >= required if direction == "at_least" else actual <= required
                    if result != ("threshold_met" if met else "threshold_missed"):
                        self.issue("threshold_mismatch", f"{path}.result", "Result differs from the planned threshold comparison.")

    def check_items(self):
        for stage, checker in (
            ("opportunities", self.opportunity), ("requirements", self.requirement),
            ("measurements", self.measurement), ("outcomes", self.outcome),
        ):
            for item, path in self.items[stage].values():
                self.text(item, "statement", path)
                stances = self.citations(item, path)
                if stage in ("opportunities", "requirements"):
                    checker(item, path, stances)
                else:
                    checker(item, path)
        if self.items["measurements"]:
            roles = {item.get("role") for item, _ in self.items["measurements"].values() if isinstance(item.get("role"), str)}
            for role in ("primary", "guardrail"):
                if role not in roles:
                    self.issue("missing_metric_role", "measurements", f"Include a {role} metric.")
        reviewed = {}
        for item, path in self.items["outcomes"].values():
            metric_id = item.get("metric_id")
            if isinstance(metric_id, str):
                self.register(reviewed, metric_id, item, f"{path}.metric_id")
        if self.items["outcomes"]:
            for metric_id in sorted(self.items["measurements"].keys() - reviewed.keys()):
                self.issue("missing_outcome", "outcomes", f"Record an outcome or missing-data status for {metric_id!r}.")

    def report(self, exit_code):
        return {"schema_version": 1, "ok": exit_code == 0, "exit_code": exit_code,
                "counts": self.counts, "issues": self.issues}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


def reject_constant(token):
    raise ValueError(f"non-JSON numeric constant {token}")


def load_json(path, audit):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys,
                          parse_float=Decimal, parse_constant=reject_constant)
    except (OSError, ValueError, ArithmeticError, RecursionError) as exc:
        audit.issue("input_error", str(path), str(exc))
        return None


class JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        audit = Audit()
        audit.issue("arguments", "command", message)
        print(json.dumps(audit.report(2), indent=2))
        self.exit(2)


def main(argv=None):
    parser = JsonArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True, help="Source ledger JSON file")
    parser.add_argument("artifacts", type=Path, nargs="+", help="Stage JSON files including referenced parent stages")
    args = parser.parse_args(argv)
    audit = Audit()
    ledger = load_json(args.evidence, audit)
    artifacts = [(path, load_json(path, audit)) for path in args.artifacts]
    if audit.issues:
        exit_code = 2
    else:
        audit.load_sources(ledger, str(args.evidence))
        for path, artifact in artifacts:
            audit.load_artifact(artifact, str(path))
        audit.check_items()
        exit_code = 1 if audit.issues else 0
    print(json.dumps(audit.report(exit_code), indent=2))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())

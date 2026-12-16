"""Validate recommendation files against recommendation.schema.json plus cross-field rules.

Usage:
    python -m delivery.validate FILE [FILE ...] [--action ACTION.yaml]

Exits 0 when every file is valid, 1 otherwise, 2 on a usage error. With --action, each
recommendation is also checked against the playbook action that produced it.

The cross-field rules include number tracing: every number in the recommendation's prose
must match a figure, so the LLM cannot introduce a number of its own (CLAUDE.md rule 5).
"""

from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parent / "schema" / "recommendation.schema.json"

# A number is a run of digits, optionally with , or . separators. Digits glued to letters
# (GA4, H1) are names, not numbers.
_NUMBER = re.compile(r"(?<![A-Za-z0-9])\d+(?:[.,]\d+)*(?![A-Za-z])")

_TEXT_FIELDS = ("title", "headline", "observe", "means", "action", "expect", "hypothesis", "success")

_NOT_FIRED_CODES = {
    "blocked": {"prerequisite_unsatisfied", "prerequisite_unknown"},
    "unknown": {"missing_input", "stale_data", "unresolved_parameter", "excluded"},
    "insufficient_data": {"below_sample_gate"},
}


@lru_cache(maxsize=1)
def _validator() -> Draft202012Validator:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def numbers_in(text: str) -> list[str]:
    """Return the numbers written in a piece of text, as written."""
    return _NUMBER.findall(text)


def _schema_errors(doc: Any) -> list[str]:
    errors = sorted(_validator().iter_errors(doc), key=lambda e: list(e.absolute_path))
    out = []
    for err in errors:
        where = "/".join(str(p) for p in err.absolute_path) or "(root)"
        out.append(f"{where}: {err.message}")
    return out


def _duplicates(values: list[str]) -> list[str]:
    seen: set[str] = set()
    return sorted({v for v in values if v in seen or seen.add(v)})


def _parse(kind: type, value: str, where: str, errors: list[str]) -> Any:
    try:
        return kind.fromisoformat(value)
    except ValueError:
        errors.append(f"{where}: {value!r} is not an ISO 8601 {kind.__name__}")
        return None


def _prose(doc: dict) -> list[tuple[str, str]]:
    """Every free-text string a reader sees, with where it lives."""
    out = [(f"text/{k}", v) for k, v in doc["text"].items() if k in _TEXT_FIELDS]
    out += [(f"reasons/{i}/detail", r["detail"]) for i, r in enumerate(doc.get("reasons") or [])]
    out += [(f"prerequisites/{i}/detail", p["detail"]) for i, p in enumerate(doc["prerequisites"])]
    out += [(f"parameters/{i}/basis", p["basis"]) for i, p in enumerate(doc["parameters"])]
    if doc.get("impact"):
        out.append(("impact/basis", doc["impact"]["basis"]))
    if doc.get("confidence"):
        out.append(("confidence/basis", doc["confidence"]["basis"]))
    if doc.get("verification"):
        out.append(("verification/check", doc["verification"]["check"]))
    return out


def _semantic_errors(doc: dict) -> list[str]:
    errors: list[str] = []
    figures = {f["id"]: f for f in doc["figures"]}

    for name, values in (
        ("figure id", [f["id"] for f in doc["figures"]]),
        ("condition id", [c["id"] for c in doc["conditions"]]),
        ("parameter", [p["name"] for p in doc["parameters"]]),
        ("prerequisite", [p["action_id"] for p in doc["prerequisites"]]),
    ):
        for dup in _duplicates(values):
            errors.append(f"duplicate {name} {dup!r}")

    # Figures: an unknown value must not print as a number.
    for f in doc["figures"]:
        if f["value"] is None and numbers_in(f["display"]):
            errors.append(f"figures/{f['id']}: value is null but display {f['display']!r} shows a number")
        if f["value"] is not None and not numbers_in(f["display"]):
            errors.append(f"figures/{f['id']}: display {f['display']!r} does not show the value")

    # References to figures.
    for c in doc["conditions"]:
        for ref in c["figures"]:
            if ref not in figures:
                errors.append(f"conditions/{c['id']}: unknown figure {ref!r}")
            elif c["result"] != "unknown" and figures[ref]["value"] is None:
                errors.append(f"conditions/{c['id']}: result {c['result']} relies on figure {ref!r}, which is unknown")
    for p in doc["parameters"]:
        if p["figure"] is not None and p["figure"] not in figures:
            errors.append(f"parameters/{p['name']}: unknown figure {p['figure']!r}")
        if (p["figure"] is None) != (p["resolved_from"] is None):
            errors.append(f"parameters/{p['name']}: figure and resolved_from must both be set or both be null")
        if p["figure"] in figures and figures[p["figure"]]["value"] is None:
            errors.append(f"parameters/{p['name']}: resolved from {p['resolved_from']} but its figure is null")
    impact = doc.get("impact")
    if impact:
        for bound in ("low", "high"):
            ref = impact[bound]
            if ref is not None and ref not in figures:
                errors.append(f"impact/{bound}: unknown figure {ref!r}")

    # State consistency.
    state = doc["state"]
    reasons = doc.get("reasons") or []
    codes = {r["code"] for r in reasons}
    open_prereqs = [p for p in doc["prerequisites"] if p["status"] != "satisfied"]
    if state == "fired":
        if reasons:
            errors.append("state fired: reasons must be empty")
        if not any(c["result"] is True for c in doc["conditions"]):
            errors.append("state fired: at least one condition must be true")
        if open_prereqs:
            errors.append("state fired: every prerequisite must be satisfied")
        if "confidence" not in doc:
            errors.append("state fired: confidence is required")
    else:
        if not reasons:
            errors.append(f"state {state}: reasons are required")
        elif not codes & _NOT_FIRED_CODES[state]:
            allowed = ", ".join(sorted(_NOT_FIRED_CODES[state]))
            errors.append(f"state {state}: needs a reason with code {allowed}")
        if impact and (impact["low"] or impact["high"]):
            errors.append(f"state {state}: impact must not carry an estimate")
        if state == "blocked" and not open_prereqs:
            errors.append("state blocked: needs a prerequisite that is unsatisfied or unknown")
    if "unresolved_parameter" in codes and all(p["figure"] is not None for p in doc["parameters"]):
        errors.append("reason unresolved_parameter: no parameter is unresolved")

    # Dates. Conversions are backdated, so an unsettled window must say so (rule 8).
    as_of = doc["as_of"]
    _parse(datetime, as_of["generated_at"].replace("Z", "+00:00"), "as_of/generated_at", errors)
    through = _parse(date, as_of["data_through"], "as_of/data_through", errors)
    start = _parse(date, as_of["window"]["from"], "as_of/window/from", errors)
    end = _parse(date, as_of["window"]["to"], "as_of/window/to", errors)
    if start and end and start > end:
        errors.append("as_of/window: from is after to")
    if end and through and end > through:
        errors.append("as_of/window: to is after data_through")
    if not as_of["conversions_settled"] and "settlement_note" not in as_of:
        errors.append("as_of: settlement_note is required while conversions are not settled")
    for f in doc["figures"]:
        if "as_of" in f["source"]:
            _parse(date, f["source"]["as_of"], f"figures/{f['id']}/source/as_of", errors)
    if doc.get("decision"):
        _parse(datetime, doc["decision"]["at"].replace("Z", "+00:00"), "decision/at", errors)

    # Provenance and review.
    prov = doc["provenance"]
    if prov["independent_source_count"] > len(prov["source_ids"]):
        errors.append("provenance: independent_source_count exceeds the number of sources")
    for i, ev in enumerate(prov["evidence"]):
        if ev["source_id"] not in prov["source_ids"]:
            errors.append(f"provenance/evidence/{i}: source {ev['source_id']!r} is not in source_ids")
    if doc["review"]["rejected"] > doc["review"]["shown"]:
        errors.append("review: rejected exceeds shown")

    # Number tracing: every number in the prose must be one the figures show.
    allowed = {n for f in doc["figures"] for n in numbers_in(f["display"])}
    for key in ("effort_minutes",):
        if key in doc:
            allowed.add(str(doc[key]))
    if doc.get("verification"):
        allowed.add(str(doc["verification"]["after_days"]))
    for where, text in _prose(doc):
        for n in numbers_in(text):
            if n not in allowed:
                errors.append(f"{where}: number {n} is not traced to a figure")
    return errors


def validate_recommendation(doc: Any) -> list[str]:
    """Return every problem found; an empty list means the recommendation is valid."""
    errors = _schema_errors(doc)
    if errors:
        return errors
    return _semantic_errors(doc)


def check_against_action(rec: dict, action: dict) -> list[str]:
    """Check that a recommendation matches the playbook action that produced it."""
    errors = []
    ra = rec["action"]
    for key, expected in (
        ("id", action["id"]),
        ("version", action["version"]),
        ("category", action["category"]),
        ("platform", action["channel"]["platform"]),
        ("output_kind", action["output"]["kind"]),
    ):
        if ra[key] != expected:
            errors.append(f"action/{key}: {ra[key]!r} does not match the action's {expected!r}")
    want = {c["id"] for c in action["trigger"]["conditions"]}
    have = {c["id"] for c in rec["conditions"]}
    if want != have:
        errors.append(f"conditions: expected {sorted(want)}, got {sorted(have)}")
    expressions = {c["id"]: c["expression"] for c in action["trigger"]["conditions"]}
    for c in rec["conditions"]:
        if c["id"] in expressions and c["expression"] != expressions[c["id"]]:
            errors.append(f"conditions/{c['id']}: expression differs from the action")
    want = set(action["trigger"].get("parameters", {}))
    have = {p["name"] for p in rec["parameters"]}
    if want != have:
        errors.append(f"parameters: expected {sorted(want)}, got {sorted(have)}")
    if rec["provenance"]["candidate_id"] != action["provenance"]["candidate_id"]:
        errors.append("provenance/candidate_id: does not match the action")
    return errors


def _load(path: str | Path) -> Any:
    text = Path(path).read_text(encoding="utf-8")
    return json.loads(text) if str(path).endswith(".json") else yaml.safe_load(text)


def validate_file(path: str | Path, action: dict | None = None) -> list[str]:
    try:
        doc = _load(path)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        return [f"cannot read: {exc}"]
    errors = validate_recommendation(doc)
    if not errors and action is not None:
        errors = check_against_action(doc, action)
    return errors


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    action = None
    if "--action" in args:
        i = args.index("--action")
        if i + 1 >= len(args):
            print("--action needs a file", file=sys.stderr)
            return 2
        try:
            action = _load(args[i + 1])
        except (OSError, ValueError, yaml.YAMLError) as exc:
            print(f"{args[i + 1]}: cannot read: {exc}", file=sys.stderr)
            return 2
        del args[i : i + 2]
    if not args:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    failed = False
    for path in args:
        errors = validate_file(path, action)
        if errors:
            failed = True
            print(f"{path}: INVALID")
            for err in errors:
                print(f"  - {err}")
        else:
            print(f"{path}: ok")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

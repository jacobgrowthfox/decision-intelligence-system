"""Validate playbook action files against action.schema.json plus cross-field rules.

Usage:
    python -m playbook.validate FILE [FILE ...]

Exits 0 when every file is valid, 1 otherwise. Condition expressions are parsed and
checked here, never evaluated.
"""

from __future__ import annotations

import ast
import json
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parent / "schema" / "action.schema.json"

_ALLOWED_NODES = (
    ast.Expression,
    ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div,
    ast.UnaryOp, ast.Not, ast.USub, ast.UAdd,
    ast.BoolOp, ast.And, ast.Or,
    ast.Compare, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq,
    ast.Name, ast.Load,
    ast.Constant,
)


@lru_cache(maxsize=1)
def _validator() -> Draft202012Validator:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def expression_names(expr: str) -> set[str]:
    """Return the names used in a restricted expression.

    Raises ValueError if the expression is not valid or uses anything beyond
    arithmetic, comparisons, and/or/not, names and numeric literals.
    """
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"not a valid expression: {exc.msg}") from None
    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_NODES):
            raise ValueError(f"disallowed syntax: {type(node).__name__}")
        if isinstance(node, ast.Constant) and (
            isinstance(node.value, bool) or not isinstance(node.value, (int, float))
        ):
            raise ValueError(f"only numeric literals are allowed, got {node.value!r}")
        if isinstance(node, ast.Name):
            names.add(node.id)
    return names


def _schema_errors(doc: Any) -> list[str]:
    errors = []
    for err in sorted(_validator().iter_errors(doc), key=lambda e: list(e.absolute_path)):
        where = "/".join(str(p) for p in err.absolute_path) or "<root>"
        errors.append(f"{where}: {err.message}")
    return errors


LAYER_ORDER = ("house_policy", "account_calibrated", "client_profile")


def _duplicates(values: list[str]) -> list[str]:
    return sorted({v for v in values if values.count(v) > 1})


def _semantic_errors(doc: dict) -> list[str]:
    errors: list[str] = []
    trigger = doc["trigger"]
    inputs = [i["name"] for i in trigger["inputs"]]
    params = trigger["parameters"]
    limits = {i["name"] for i in trigger["inputs"] if i.get("role") == "approved_limit"}
    sensitivities = {n for n, p in params.items() if p["role"] == "alert_sensitivity"}

    for name in _duplicates(inputs):
        errors.append(f"trigger/inputs: duplicate input '{name}'")
    for name in sorted(set(inputs) & set(params)):
        errors.append(f"trigger: '{name}' is both an input and a parameter")
    declared = set(inputs) | set(params)

    expressions = [
        (f"trigger/conditions/{i}/expression", c["expression"], True)
        for i, c in enumerate(trigger["conditions"])
    ] + [
        (f"exclusions/{i}/condition", ex["condition"], False)
        for i, ex in enumerate(doc["exclusions"])
    ]
    used: set[str] = set()
    used_in_conditions: set[str] = set()
    for where, expr, is_condition in expressions:
        try:
            names = expression_names(expr)
        except ValueError as exc:
            errors.append(f"{where}: {exc}")
            continue
        for name in sorted(names - declared):
            errors.append(f"{where}: '{name}' is not a declared input or parameter")
        mixed_limits, mixed_sens = names & limits, names & sensitivities
        if mixed_limits and mixed_sens:
            errors.append(
                f"{where}: approved limit {sorted(mixed_limits)} is combined with alert "
                f"sensitivity {sorted(mixed_sens)}; a tolerance must never relax an approved limit"
            )
        used |= names
        if is_condition:
            used_in_conditions |= names

    for name in inputs:
        if name not in used:
            errors.append(f"trigger/inputs: '{name}' is not used by any condition or exclusion")
    for name in sorted(limits - used_in_conditions):
        errors.append(f"trigger/inputs: approved limit '{name}' needs its own condition")
    for name in params:
        if name not in used_in_conditions:
            errors.append(f"trigger/parameters: '{name}' is not used by any condition")

    for name, param in params.items():
        layers = [layer["layer"] for layer in param["resolution"]]
        for layer in _duplicates(layers):
            errors.append(f"trigger/parameters/{name}/resolution: layer '{layer}' appears more than once")
        ranks = [LAYER_ORDER.index(layer) for layer in layers]
        if ranks != sorted(ranks):
            errors.append(
                f"trigger/parameters/{name}/resolution: layers must be ordered {', '.join(LAYER_ORDER)}"
            )

    if params and not any(s["kind"] == "show_parameter_basis" for s in doc["safeguards"]):
        errors.append("safeguards: actions with parameters need a show_parameter_basis safeguard")

    for cid in _duplicates([c["id"] for c in trigger["conditions"]]):
        errors.append(f"trigger/conditions: duplicate id '{cid}'")
    for ex_id in _duplicates([ex["id"] for ex in doc["exclusions"]]):
        errors.append(f"exclusions: duplicate id '{ex_id}'")

    prov = doc["provenance"]
    if prov["independent_source_count"] > len(prov["source_ids"]):
        errors.append(
            "provenance/independent_source_count: exceeds the number of listed source_ids"
        )
    for i, ev in enumerate(prov["evidence"]):
        if ev["source_id"] not in prov["source_ids"]:
            errors.append(
                f"provenance/evidence/{i}/source_id: '{ev['source_id']}' is not in source_ids"
            )

    paths = [p for group in doc["eval_cases"].values() for p in group]
    for path in _duplicates(paths):
        errors.append(f"eval_cases: '{path}' is listed more than once")
    return errors


def validate_action(doc: Any) -> list[str]:
    """Return a list of problems with an action document; empty means valid."""
    errors = _schema_errors(doc)
    if errors:
        return errors  # cross-field checks assume the structure is sound
    return _semantic_errors(doc)


def validate_file(path: str | Path) -> list[str]:
    try:
        doc = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        return [f"cannot read: {exc}"]
    return validate_action(doc)


def main(argv: list[str] | None = None) -> int:
    paths = sys.argv[1:] if argv is None else argv
    if not paths:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    failed = False
    for path in paths:
        errors = validate_file(path)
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

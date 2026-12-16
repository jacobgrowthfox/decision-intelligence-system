"""Load, validate and resolve GrowthFox house policy (playbook/policy/house_policy.yaml).

House policy is the first layer of parameter resolution (ADR 0002). Its values are GrowthFox
operational policy chosen by the owner, not expert claims (ADR 0004).

Usage:
    python -m playbook.policy [FILE]

Exits 0 when the file is valid, 1 otherwise.

In code:
    from playbook.policy import resolve
    resolve("budget_pacing.alert_tolerance")   # -> 0.15, or None when the value is unset

A ref that does not exist raises UnknownRefError: a typo is a bug, not an unset value. An
unset (null) value resolves to None, so the action emits `unknown`.
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterator

import yaml

POLICY_PATH = Path(__file__).resolve().parent / "policy" / "house_policy.yaml"

OWNER = "GrowthFox"
STATUSES = ("draft", "active", "superseded")
DECIDED_BY = ("owner",)
_SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
_KEY = re.compile(r"^[a-z][a-z0-9_]*$")

# Units a value may carry. Units starting with "fraction_" are stored as fractions and must
# lie between 0 and 1 (a percentage of 15% is stored as 0.15).
UNITS = (
    "fraction_of_planned_spend",
    "fraction_of_daily_budget",
    "fraction_of_eligible_impressions",
    "fraction_of_campaign_spend",
    "fraction_above_base",
    "fraction_below_base",
    "multiple_of_cost_per_outcome_ceiling",
    "multiple_of_campaign_cpa",
    "account_currency",
    "days",
    "count",
)
_INTEGER_UNITS = ("days", "count")
_REQUIRED = ("value", "unit", "description", "decided_on", "decided_by")
_OPTIONAL = ("reason", "informed_by", "account_calibration")


class PolicyError(ValueError):
    """The policy file is invalid. `errors` lists every problem found."""

    def __init__(self, errors: list[str]):
        super().__init__("invalid house policy:\n  " + "\n  ".join(errors))
        self.errors = errors


class UnknownRefError(KeyError):
    """A house_policy ref names a key that is not in the policy file."""


@dataclass(frozen=True)
class HousePolicy:
    version: str
    status: str
    entries: dict[str, dict]  # dotted ref -> entry

    def has(self, ref: str) -> bool:
        return ref in self.entries

    def resolve(self, ref: str) -> float | int | None:
        """The value for a ref, or None when the owner left it unset."""
        if ref not in self.entries:
            raise UnknownRefError(ref)
        return self.entries[ref]["value"]


def _is_number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_date(v: Any) -> bool:
    if isinstance(v, dt.date) and not isinstance(v, dt.datetime):
        return True
    if isinstance(v, str):
        try:
            dt.date.fromisoformat(v)
            return True
        except ValueError:
            return False
    return False


def _walk(node: Any, path: tuple[str, ...]) -> Iterator[tuple[str, Any]]:
    """Yield (dotted ref, entry) for every leaf. A leaf is a mapping with a `value` key."""
    if isinstance(node, dict) and "value" in node:
        yield ".".join(path), node
        return
    if not isinstance(node, dict) or not node:
        yield ".".join(path), node  # reported as not an entry
        return
    for key, child in node.items():
        yield from _walk(child, path + (str(key),))


def _entry_errors(ref: str, e: Any) -> list[str]:
    if not isinstance(e, dict) or "value" not in e:
        return [f"values.{ref}: not an entry (a mapping with value, unit, description, decided_on, decided_by)"]
    errors = []
    for part in ref.split("."):
        if not _KEY.match(part):
            errors.append(f"values.{ref}: key '{part}' must be lower_snake_case")
    for f in _REQUIRED:
        if f not in e:
            errors.append(f"values.{ref}: missing '{f}'")
    for f in sorted(set(e) - set(_REQUIRED) - set(_OPTIONAL)):
        errors.append(f"values.{ref}: unknown field '{f}'")

    unit, value = e.get("unit"), e.get("value")
    if unit not in UNITS:
        errors.append(f"values.{ref}: unit {unit!r} is not one of {', '.join(UNITS)}")
    if value is not None:
        if not _is_number(value):
            errors.append(f"values.{ref}: value must be a number or null, got {value!r}")
        elif isinstance(unit, str):
            if unit.startswith("fraction_") and not 0 <= value <= 1:
                errors.append(f"values.{ref}: a fraction must lie between 0 and 1, got {value}")
            elif unit in _INTEGER_UNITS and (value < 0 or value != int(value)):
                errors.append(f"values.{ref}: {unit} must be a non-negative whole number, got {value}")
            elif unit.startswith("multiple_of_") and value <= 0:
                errors.append(f"values.{ref}: a multiple must be positive, got {value}")
            elif unit == "account_currency" and value < 0:
                errors.append(f"values.{ref}: an amount must not be negative, got {value}")

    if "description" in e and not (isinstance(e["description"], str) and e["description"].strip()):
        errors.append(f"values.{ref}: description must be a non-empty string")
    if "decided_on" in e and not _is_date(e["decided_on"]):
        errors.append(f"values.{ref}: decided_on must be an ISO 8601 date")
    if "decided_by" in e and e["decided_by"] not in DECIDED_BY:
        errors.append(f"values.{ref}: decided_by must be one of {DECIDED_BY}")
    if "reason" in e and not (isinstance(e["reason"], str) and e["reason"].strip()):
        errors.append(f"values.{ref}: reason must be a non-empty string when present")
    if "informed_by" in e:
        ib = e["informed_by"]
        if not (isinstance(ib, list) and ib and all(isinstance(s, str) and s.strip() for s in ib)):
            errors.append(f"values.{ref}: informed_by must be a non-empty list of strings")

    if "account_calibration" in e:
        cal = e["account_calibration"]
        if not isinstance(cal, dict) or set(cal) != {"allowed", "min_history_days"}:
            errors.append(f"values.{ref}: account_calibration needs exactly 'allowed' and 'min_history_days'")
        else:
            allowed, days = cal["allowed"], cal["min_history_days"]
            if not isinstance(allowed, bool):
                errors.append(f"values.{ref}: account_calibration.allowed must be true or false")
            elif not allowed and days is not None:
                errors.append(f"values.{ref}: min_history_days must be null when calibration is not allowed")
            elif allowed and not (isinstance(days, int) and not isinstance(days, bool) and days > 0):
                errors.append(f"values.{ref}: min_history_days must be a positive whole number when calibration is allowed")
    return errors


def validate(doc: Any) -> list[str]:
    """Return every problem with a parsed policy document; empty when valid."""
    if not isinstance(doc, dict):
        return ["<root>: must be a mapping"]
    errors = []
    for f in ("version", "owner", "status", "note", "values"):
        if f not in doc:
            errors.append(f"<root>: missing '{f}'")
    for f in sorted(set(doc) - {"version", "owner", "status", "note", "values"}):
        errors.append(f"<root>: unknown field '{f}'")
    if "version" in doc and not (isinstance(doc["version"], str) and _SEMVER.match(doc["version"])):
        errors.append("version: must be a semantic version string such as '1.2.0'")
    if "owner" in doc and doc["owner"] != OWNER:
        errors.append(f"owner: must be '{OWNER}'")
    if "status" in doc and doc["status"] not in STATUSES:
        errors.append(f"status: must be one of {', '.join(STATUSES)}")
    if "note" in doc and not (isinstance(doc["note"], str) and "not expert" in doc["note"]):
        errors.append("note: must state that the values are operational policy, not expert claims")
    values = doc.get("values")
    if "values" in doc:
        if not isinstance(values, dict) or not values:
            errors.append("values: must be a non-empty mapping")
        else:
            for ref, entry in _walk(values, ()):
                errors.extend(_entry_errors(ref, entry))
    return errors


def parse(doc: Any) -> HousePolicy:
    errors = validate(doc)
    if errors:
        raise PolicyError(errors)
    return HousePolicy(
        version=doc["version"],
        status=doc["status"],
        entries=dict(_walk(doc["values"], ())),
    )


def load(path: str | Path = POLICY_PATH) -> HousePolicy:
    """Load and validate a policy file. Raises PolicyError when it is invalid."""
    return parse(yaml.safe_load(Path(path).read_text(encoding="utf-8")))


@lru_cache(maxsize=1)
def _default() -> HousePolicy:
    return load(POLICY_PATH)


def resolve(ref: str, policy: HousePolicy | None = None) -> float | int | None:
    """Resolve a house_policy ref to its value, or None when unset (the action emits unknown)."""
    return (policy or _default()).resolve(ref)


def house_policy_refs(action: dict) -> list[str]:
    """Every house_policy ref named in an action's trigger parameters."""
    refs = []
    for param in ((action.get("trigger") or {}).get("parameters") or {}).values():
        for layer in param.get("resolution") or []:
            if layer.get("layer") == "house_policy" and layer.get("ref"):
                refs.append(layer["ref"])
    return refs


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) > 1:
        print("usage: python -m playbook.policy [FILE]", file=sys.stderr)
        return 2
    path = Path(args[0]) if args else POLICY_PATH
    try:
        policy = load(path)
    except (OSError, yaml.YAMLError) as exc:
        print(f"FAIL {path}: {exc}")
        return 1
    except PolicyError as exc:
        print(f"FAIL {path}")
        for err in exc.errors:
            print(f"  {err}")
        return 1
    unset = sorted(r for r, e in policy.entries.items() if e["value"] is None)
    print(f"ok   {path} (version {policy.version}, {len(policy.entries)} values, {len(unset)} unset)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

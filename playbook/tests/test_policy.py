"""Tests for playbook/policy.py and playbook/policy/house_policy.yaml (ADR 0004)."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import yaml

from playbook.policy import (
    POLICY_PATH,
    PolicyError,
    UnknownRefError,
    house_policy_refs,
    load,
    main,
    parse,
    resolve,
)

EXAMPLES = sorted((Path(__file__).resolve().parents[1] / "schema" / "examples").glob("*.yaml"))


def raw() -> dict:
    return yaml.safe_load(POLICY_PATH.read_text(encoding="utf-8"))


@pytest.fixture()
def doc() -> dict:
    return copy.deepcopy(raw())


def test_policy_file_is_valid():
    policy = load()
    assert policy.entries, "the policy file holds no values"
    assert main([]) == 0


def test_policy_is_labelled_operational_not_expert():
    d = raw()
    assert d["owner"] == "GrowthFox"
    assert "not expert" in d["note"]


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_every_house_policy_ref_in_the_examples_exists(path):
    action = yaml.safe_load(path.read_text(encoding="utf-8"))
    refs = house_policy_refs(action)
    assert refs, f"{path.name} names no house_policy refs"
    policy = load()
    missing = [r for r in refs if not policy.has(r)]
    assert missing == [], f"{path.name}: refs not in house_policy.yaml: {missing}"


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_calibration_choice_matches_the_actions(path):
    """Where policy does not allow calibration, an action's calibrated layer stays off."""
    action = yaml.safe_load(path.read_text(encoding="utf-8"))
    policy = load()
    for name, param in action["trigger"]["parameters"].items():
        house = next(l for l in param["resolution"] if l["layer"] == "house_policy")
        cal = policy.entries[house["ref"]].get("account_calibration")
        for layer in param["resolution"]:
            if layer["layer"] == "account_calibrated" and cal and not cal["allowed"]:
                assert layer.get("min_history_days") is None, f"{path.name}: {name}"


def test_fractions_lie_between_0_and_1():
    for ref, entry in load().entries.items():
        if entry["unit"].startswith("fraction_") and entry["value"] is not None:
            assert 0 <= entry["value"] <= 1, ref


@pytest.mark.parametrize("bad", [1.5, -0.1])
def test_validator_rejects_a_fraction_outside_0_and_1(doc, bad):
    doc["values"]["budget_pacing"]["alert_tolerance"]["value"] = bad
    with pytest.raises(PolicyError, match="between 0 and 1"):
        parse(doc)


def test_null_value_resolves_to_none(doc):
    doc["values"]["budget_pacing"]["alert_tolerance"]["value"] = None
    policy = parse(doc)
    assert policy.resolve("budget_pacing.alert_tolerance") is None
    assert resolve("budget_pacing.alert_tolerance", policy) is None


def test_set_value_resolves():
    assert resolve("daily_budget_underspend.underspend_tolerance") == load().entries[
        "daily_budget_underspend.underspend_tolerance"]["value"]


def test_unknown_ref_raises_rather_than_reading_as_unset():
    with pytest.raises(UnknownRefError):
        resolve("budget_pacing.no_such_value")


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda d: d.update(version="1.0"), "semantic version"),
        (lambda d: d.update(owner="someone"), "owner"),
        (lambda d: d.update(status="final"), "status"),
        (lambda d: d.update(note="Thresholds."), "not expert"),
        (lambda d: d["values"]["budget_pacing"]["alert_tolerance"].pop("decided_on"), "missing 'decided_on'"),
        (lambda d: d["values"]["budget_pacing"]["alert_tolerance"].update(decided_by="claude"), "decided_by"),
        (lambda d: d["values"]["budget_pacing"]["alert_tolerance"].update(unit="percent"), "unit"),
        (lambda d: d["values"]["budget_pacing"]["alert_tolerance"].update(value="15%"), "number or null"),
        (lambda d: d["values"]["budget_pacing"]["alert_tolerance"].update(source="expert"), "unknown field"),
        (lambda d: d["values"]["budget_pacing"]["alert_tolerance"].update(
            account_calibration={"allowed": False, "min_history_days": 90}), "must be null"),
        (lambda d: d["values"]["budget_pacing"]["alert_tolerance"].update(
            account_calibration={"allowed": True, "min_history_days": None}), "positive whole number"),
        (lambda d: d["values"]["spend_scan"]["recent_window_days"].update(value=7.5), "whole number"),
    ],
)
def test_validator_rejects(doc, mutate, message):
    mutate(doc)
    with pytest.raises(PolicyError, match=message):
        parse(doc)


def test_cli_reports_an_invalid_file(tmp_path, doc, capsys):
    doc["values"]["budget_pacing"]["alert_tolerance"]["value"] = 2
    bad = tmp_path / "bad.yaml"
    bad.write_text(yaml.safe_dump(doc), encoding="utf-8")
    assert main([str(bad)]) == 1
    assert "between 0 and 1" in capsys.readouterr().out

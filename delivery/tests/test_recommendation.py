"""Tests for delivery/validate.py and delivery/schema/recommendation.schema.json."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
import yaml

from delivery.validate import check_against_action, main, numbers_in, validate_recommendation

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES_DIR = ROOT / "delivery" / "schema" / "examples"
EXAMPLES = sorted(EXAMPLES_DIR.glob("*.example.json"))
PLAYBOOK_EXAMPLES = ROOT / "playbook" / "schema" / "examples"


def load(name: str) -> dict:
    return json.loads((EXAMPLES_DIR / f"{name}.example.json").read_text(encoding="utf-8"))


def action(name: str) -> dict:
    return yaml.safe_load((PLAYBOOK_EXAMPLES / f"{name}.example.yaml").read_text(encoding="utf-8"))


@pytest.fixture()
def fired() -> dict:
    return load("budget-pacing.fired")


@pytest.fixture()
def unknown() -> dict:
    return load("budget-pacing.unknown")


@pytest.fixture()
def blocked() -> dict:
    return load("daily-budget-underspend.blocked")


def errors_for(doc: dict) -> str:
    return "\n".join(validate_recommendation(doc))


# --- examples -------------------------------------------------------------------------


def test_there_is_an_example_per_non_trivial_state():
    states = {json.loads(p.read_text())["state"] for p in EXAMPLES}
    assert {"fired", "unknown", "blocked"} <= states


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_examples_are_valid(path):
    assert validate_recommendation(json.loads(path.read_text())) == []


@pytest.mark.parametrize(
    ("rec", "act"),
    [
        ("budget-pacing.fired", "budget-pacing"),
        ("budget-pacing.unknown", "budget-pacing"),
        ("daily-budget-underspend.blocked", "daily-budget-underspend"),
    ],
)
def test_examples_match_their_playbook_action(rec, act):
    assert check_against_action(load(rec), action(act)) == []


# --- safeguards and scope -------------------------------------------------------------


def test_auto_apply_is_never_allowed(fired):
    fired["safeguards"]["auto_apply"] = True
    assert "safeguards/auto_apply" in errors_for(fired)


def test_approval_is_always_required(fired):
    fired["safeguards"]["requires_approval"] = False
    assert "safeguards/requires_approval" in errors_for(fired)


def test_account_id_is_required(fired):
    del fired["account_id"]
    assert "account_id" in errors_for(fired)


def test_unknown_fields_are_rejected(fired):
    fired["text"]["priority_score"] = "high"
    assert "Additional properties" in errors_for(fired)


# --- number tracing -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("DKK 41,200 against DKK 34,800.", ["41,200", "34,800"]),
        ("up 18% in 7 days", ["18", "7"]),
        ("GA4 and H1 are names", []),
        ("0.25 and 1.5", ["0.25", "1.5"]),
    ],
)
def test_numbers_in(text, expected):
    assert numbers_in(text) == expected


def test_a_number_the_figures_do_not_show_is_rejected(fired):
    fired["text"]["means"] = "That is about DKK 9,000 too much."
    assert "text/means: number 9,000 is not traced to a figure" in errors_for(fired)


def test_numbers_in_reasons_and_bases_are_traced_too(unknown):
    unknown["reasons"][0]["detail"] = "Calibration needs 90 days of history."
    assert "reasons/0/detail: number 90 is not traced" in errors_for(unknown)


def test_verification_days_may_be_quoted(fired):
    fired["verification"]["check"] = "Check again after 3 days."
    assert validate_recommendation(fired) == []


def test_unknown_value_must_not_print_a_number(fired):
    fired["figures"][0]["value"] = None
    assert "value is null but display" in errors_for(fired)


def test_known_value_must_print_a_number(fired):
    fired["figures"][0]["display"] = "a lot"
    assert "does not show the value" in errors_for(fired)


# --- references -----------------------------------------------------------------------


def test_condition_figures_must_exist(fired):
    fired["conditions"][0]["figures"].append("nope")
    assert "unknown figure 'nope'" in errors_for(fired)


def test_impact_bounds_must_be_figures(fired):
    fired["impact"]["high"] = "nope"
    assert "impact/high: unknown figure" in errors_for(fired)


def test_duplicate_figure_ids_are_rejected(fired):
    fired["figures"].append(copy.deepcopy(fired["figures"][0]))
    assert "duplicate figure id 'mtd_spend'" in errors_for(fired)


def test_parameter_figure_and_layer_go_together(fired):
    fired["parameters"][0]["resolved_from"] = None
    assert "both be set or both be null" in errors_for(fired)


# --- states ---------------------------------------------------------------------------


def test_fired_needs_a_true_condition(fired):
    for c in fired["conditions"]:
        c["result"] = False
    assert "at least one condition must be true" in errors_for(fired)


def test_fired_has_no_reasons(fired):
    fired["reasons"] = [{"code": "stale_data", "detail": "Old."}]
    assert "state fired: reasons must be empty" in errors_for(fired)


def test_fired_needs_confidence(fired):
    del fired["confidence"]
    assert "confidence is required" in errors_for(fired)


def test_fired_needs_satisfied_prerequisites(fired, blocked):
    fired["prerequisites"] = blocked["prerequisites"]
    assert "every prerequisite must be satisfied" in errors_for(fired)


def test_a_decided_condition_cannot_rest_on_an_unknown_figure(fired):
    fired["figures"][-1].update(value=None, display="unknown")
    fired["parameters"][0].update(figure=None, resolved_from=None)
    assert "relies on figure 'alert_tolerance', which is unknown" in errors_for(fired)


def test_ceiling_can_fire_while_the_tolerance_is_unresolved(unknown):
    unknown["state"] = "fired"
    del unknown["reasons"]
    unknown["conditions"][1]["result"] = True
    unknown["confidence"] = {"level": "high", "basis": "Spend is complete."}
    assert validate_recommendation(unknown) == []


def test_unknown_needs_reasons(unknown):
    del unknown["reasons"]
    assert "state unknown: reasons are required" in errors_for(unknown)


def test_reason_code_must_fit_the_state(unknown):
    unknown["reasons"][0]["code"] = "below_sample_gate"
    assert "state unknown: needs a reason with code" in errors_for(unknown)


def test_unknown_carries_no_impact_estimate(unknown, fired):
    unknown["figures"].append(fired["figures"][5])
    unknown["impact"] = {"direction": "protect", "low": None, "high": "forecast_over_ceiling", "basis": "Guess."}
    assert "impact must not carry an estimate" in errors_for(unknown)


def test_blocked_needs_an_open_prerequisite(blocked):
    blocked["prerequisites"][0]["status"] = "satisfied"
    assert "state blocked: needs a prerequisite" in errors_for(blocked)


def test_insufficient_data_needs_a_sample_gate_reason(unknown):
    unknown["state"] = "insufficient_data"
    assert "needs a reason with code below_sample_gate" in errors_for(unknown)
    unknown["reasons"].append({"code": "below_sample_gate", "detail": "Too few days with data."})
    assert validate_recommendation(unknown) == []


# --- dates and settlement -------------------------------------------------------------


def test_unsettled_window_needs_a_note(fired):
    del fired["as_of"]["settlement_note"]
    assert "settlement_note is required" in errors_for(fired)


def test_settled_window_needs_no_note(fired):
    fired["as_of"]["conversions_settled"] = True
    del fired["as_of"]["settlement_note"]
    assert validate_recommendation(fired) == []


def test_window_must_be_ordered(fired):
    fired["as_of"]["window"]["from"] = "2026-12-20"
    assert "from is after to" in errors_for(fired)


def test_window_cannot_pass_data_through(fired):
    fired["as_of"]["data_through"] = "2026-12-10"
    assert "to is after data_through" in errors_for(fired)


def test_dates_must_be_iso(fired):
    fired["as_of"]["data_through"] = "15/12/2026"
    assert "not an ISO 8601 date" in errors_for(fired)


# --- provenance, review, decision -----------------------------------------------------


def test_evidence_sources_must_be_listed(fired):
    fired["provenance"]["evidence"][0]["source_id"] = "src-other"
    assert "is not in source_ids" in errors_for(fired)


def test_independent_count_cannot_exceed_sources(fired):
    fired["provenance"]["independent_source_count"] = 2
    assert "exceeds the number of sources" in errors_for(fired)


def test_rejections_cannot_exceed_showings(fired):
    fired["review"] = {"shown": 1, "rejected": 2, "often_rejected": True}
    assert "rejected exceeds shown" in errors_for(fired)


def test_a_decision_is_recorded_in_place(fired):
    fired["decision"] = {"status": "rejected", "at": "2026-12-16T09:30:00Z", "by": "user-1", "reason": "Promotion week."}
    assert validate_recommendation(fired) == []


# --- action cross-check ---------------------------------------------------------------


def test_cross_check_catches_a_different_expression(fired):
    fired["conditions"][0]["expression"] = "mtd_spend > planned_spend_to_date"
    assert "expression differs" in "\n".join(check_against_action(fired, action("budget-pacing")))


def test_cross_check_catches_missing_parameters(fired):
    fired["parameters"] = []
    assert "parameters: expected" in "\n".join(check_against_action(fired, action("budget-pacing")))


def test_cross_check_catches_the_wrong_action(fired):
    assert check_against_action(fired, action("daily-budget-underspend"))


# --- CLI ------------------------------------------------------------------------------


def test_cli_ok(capsys):
    assert main([str(p) for p in EXAMPLES]) == 0


def test_cli_with_action(capsys):
    rec = EXAMPLES_DIR / "budget-pacing.fired.example.json"
    assert main([str(rec), "--action", str(PLAYBOOK_EXAMPLES / "budget-pacing.example.yaml")]) == 0
    assert main([str(rec), "--action", str(PLAYBOOK_EXAMPLES / "daily-budget-underspend.example.yaml")]) == 1


def test_cli_invalid(tmp_path, fired, capsys):
    fired["safeguards"]["auto_apply"] = True
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(fired))
    assert main([str(path)]) == 1
    assert "INVALID" in capsys.readouterr().out


def test_cli_unreadable(tmp_path, capsys):
    path = tmp_path / "broken.json"
    path.write_text("{")
    assert main([str(path)]) == 1


def test_cli_usage(capsys):
    assert main([]) == 2
    assert main(["--action"]) == 2

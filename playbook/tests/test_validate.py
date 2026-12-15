"""Tests for playbook/validate.py and playbook/schema/action.schema.json."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

from playbook.validate import SCHEMA_PATH, expression_names, main, validate_action

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "schema" / "examples"
EXAMPLES = sorted(EXAMPLES_DIR.glob("*.example.yaml"))
EXAMPLE = EXAMPLES_DIR / "budget-pacing.example.yaml"


def load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@pytest.fixture()
def action() -> dict:
    return load(EXAMPLE)


@pytest.fixture()
def underspend() -> dict:
    return load(EXAMPLES_DIR / "daily-budget-underspend.example.yaml")


def errors_for(doc: dict) -> str:
    return "\n".join(validate_action(doc))


def test_schema_is_valid_draft_2020_12():
    Draft202012Validator.check_schema(json.loads(SCHEMA_PATH.read_text(encoding="utf-8")))


def test_there_are_examples():
    assert {p.name for p in EXAMPLES} >= {
        "budget-pacing.example.yaml",
        "daily-budget-underspend.example.yaml",
    }


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_examples_are_valid(path):
    assert validate_action(load(path)) == []


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_examples_are_not_promoted(path):
    assert load(path)["status"] == "draft"
    assert not (Path(__file__).resolve().parents[1] / "actions").exists()


def test_actions_hold_no_threshold_numbers(action):
    tolerance = action["trigger"]["parameters"]["alert_tolerance"]
    assert "default" not in tolerance
    assert "Additional properties" in errors_for(
        {**action, "trigger": {**action["trigger"], "parameters": {
            "alert_tolerance": {**tolerance, "default": 0.1}}}}
    )


def test_budget_pacing_checks_ceiling_without_tolerance(action):
    by_id = {c["id"]: c["expression"] for c in action["trigger"]["conditions"]}
    assert by_id["forecast_exceeds_ceiling"] == "forecast_period_spend > approved_spend_ceiling"
    assert "alert_tolerance" not in by_id["forecast_exceeds_ceiling"]


# --- structure (JSON Schema) -------------------------------------------------------

@pytest.mark.parametrize("category", ["setup", "spend", "creative", "audiences"])
def test_each_category_is_accepted(action, category):
    action["category"] = category
    assert validate_action(action) == []


def test_unknown_category_is_rejected(action):
    action["category"] = "bidding"
    assert "category" in errors_for(action)


@pytest.mark.parametrize("field", ["category", "channel", "trigger", "exclusions", "safeguards", "provenance", "eval_cases"])
def test_required_fields(action, field):
    del action[field]
    assert f"'{field}' is a required property" in errors_for(action)


def test_unknown_top_level_field_is_rejected(action):
    action["production_eligible"] = True
    assert "Additional properties are not allowed" in errors_for(action)


def test_meta_platform_with_objectives(action):
    action["channel"] = {"platform": "meta_ads", "campaign_types": ["sales", "leads"]}
    assert validate_action(action) == []


def test_campaign_types_must_match_platform(action):
    action["channel"] = {"platform": "meta_ads", "campaign_types": ["search"]}
    assert "channel/campaign_types/0" in errors_for(action)
    action["channel"] = {"platform": "google_ads", "campaign_types": ["leads"]}
    assert "channel/campaign_types/0" in errors_for(action)


def test_unknown_platform_is_rejected(action):
    action["channel"]["platform"] = "tiktok_ads"
    assert "channel/platform" in errors_for(action)


def test_any_campaign_type_must_stand_alone(action):
    action["channel"]["campaign_types"] = ["any", "search"]
    assert "channel/campaign_types" in errors_for(action)


def test_specific_campaign_types_are_accepted(action):
    action["channel"]["campaign_types"] = ["search", "shopping"]
    assert validate_action(action) == []


@pytest.mark.parametrize("kind", ["human_approval", "no_automatic_mutation"])
def test_mandatory_safeguards(action, kind):
    action["safeguards"] = [s for s in action["safeguards"] if s["kind"] != kind]
    assert "safeguards" in errors_for(action)


def test_house_policy_layer_needs_ref(action):
    action["trigger"]["parameters"]["alert_tolerance"]["resolution"][0] = {"layer": "house_policy"}
    assert "resolution/0" in errors_for(action)


def test_single_layer_resolution_is_valid(action):
    action["trigger"]["parameters"]["alert_tolerance"]["resolution"] = [
        {"layer": "client_profile", "ref": "overrides.budget_pacing.alert_tolerance"}
    ]
    assert validate_action(action) == []


def test_layers_must_be_in_order(action):
    layers = action["trigger"]["parameters"]["alert_tolerance"]["resolution"]
    layers.reverse()
    assert "layers must be ordered house_policy, account_calibrated, client_profile" in errors_for(action)


def test_layers_must_be_unique(action):
    layers = action["trigger"]["parameters"]["alert_tolerance"]["resolution"]
    layers.insert(1, copy.deepcopy(layers[0]))
    assert "layer 'house_policy' appears more than once" in errors_for(action)


def test_parameters_need_show_parameter_basis(action):
    action["safeguards"] = [s for s in action["safeguards"] if s["kind"] != "show_parameter_basis"]
    assert "show_parameter_basis" in errors_for(action)


def test_tolerance_may_not_relax_approved_limit(action):
    action["trigger"]["conditions"][1]["expression"] = (
        "forecast_period_spend > approved_spend_ceiling * (1 + alert_tolerance)"
    )
    assert "a tolerance must never relax an approved limit" in errors_for(action)


def test_approved_limit_needs_its_own_condition(action):
    del action["trigger"]["conditions"][1]
    assert "approved limit 'approved_spend_ceiling' needs its own condition" in errors_for(action)


def test_conditions_are_required(action):
    action["trigger"]["conditions"] = []
    assert "trigger/conditions" in errors_for(action)


def test_duplicate_condition_id_is_rejected(action):
    action["trigger"]["conditions"][1]["id"] = action["trigger"]["conditions"][0]["id"]
    assert "duplicate id 'ahead_of_schedule'" in errors_for(action)


def test_window_days_must_be_positive(underspend):
    underspend["trigger"]["window_days"] = 0
    assert "trigger/window_days" in errors_for(underspend)


@pytest.mark.parametrize("field", ["on_missing_inputs", "on_stale_data"])
def test_missing_or_stale_data_must_emit_unknown(action, field):
    action["trigger"][field] = "fire"
    assert f"trigger/{field}" in errors_for(action)


def test_eval_cases_need_all_three_kinds(action):
    del action["eval_cases"]["contradictory"]
    assert "'contradictory' is a required property" in errors_for(action)


def test_eval_case_paths_must_be_under_evals_cases(action):
    action["eval_cases"]["normal"] = ["tests/overpacing.yaml"]
    assert "eval_cases/normal/0" in errors_for(action)


def test_candidate_path_must_be_in_candidate_actions(action):
    action["provenance"]["candidate_path"] = "playbook/actions/act-budget-pacing.yaml"
    assert "provenance/candidate_path" in errors_for(action)


def test_evidence_is_required(action):
    action["provenance"]["evidence"] = []
    assert "provenance/evidence" in errors_for(action)


# --- cross-field rules (validate.py) -----------------------------------------------

def test_condition_may_only_use_declared_names(action):
    action["trigger"]["conditions"][0]["expression"] += " + buffer"
    assert "'buffer' is not a declared input or parameter" in errors_for(action)


def test_exclusion_may_only_use_declared_names(action):
    action["exclusions"][0]["condition"] = "not has_budget"
    assert "exclusions/0/condition: 'has_budget'" in errors_for(action)


@pytest.mark.parametrize(
    "expr",
    [
        "max(mtd_spend, planned_spend_to_date) > 0",
        "mtd_spend.real > 0",
        "__import__('os')",
        "mtd_spend > 'high'",
        "has_fixed_budget == True",
        "mtd_spend ** 2 > 0",
        "mtd_spend >",
    ],
)
def test_condition_rejects_unsafe_or_invalid_expressions(action, expr):
    action["trigger"]["conditions"][0]["expression"] = expr
    assert "trigger/conditions/0/expression" in errors_for(action)


def test_expression_names():
    assert expression_names("a / b > (c / d) + t and not e") == {"a", "b", "c", "d", "t", "e"}


def test_unused_input_is_rejected(action):
    action["trigger"]["inputs"].append({"name": "clicks", "type": "integer", "source": "warehouse"})
    assert "'clicks' is not used" in errors_for(action)


def test_parameter_must_be_used_by_condition(action):
    action["trigger"]["parameters"]["buffer"] = copy.deepcopy(
        action["trigger"]["parameters"]["alert_tolerance"]
    )
    assert "trigger/parameters: 'buffer' is not used" in errors_for(action)


def test_duplicate_input_is_rejected(action):
    action["trigger"]["inputs"].append(copy.deepcopy(action["trigger"]["inputs"][0]))
    assert "duplicate input 'mtd_spend'" in errors_for(action)


def test_input_and_parameter_names_must_differ(action):
    action["trigger"]["parameters"]["mtd_spend"] = copy.deepcopy(
        action["trigger"]["parameters"]["alert_tolerance"]
    )
    assert "'mtd_spend' is both an input and a parameter" in errors_for(action)


def test_duplicate_exclusion_id_is_rejected(action):
    action["exclusions"][1]["id"] = action["exclusions"][0]["id"]
    assert "exclusions: duplicate id 'no_fixed_budget'" in errors_for(action)


def test_independent_source_count_cannot_exceed_sources(action):
    action["provenance"]["independent_source_count"] = 2
    assert "independent_source_count" in errors_for(action)


def test_evidence_source_must_be_listed(action):
    action["provenance"]["evidence"][0]["source_id"] = "src-other"
    assert "'src-other' is not in source_ids" in errors_for(action)


def test_duplicate_eval_case_is_rejected(action):
    action["eval_cases"]["contradictory"].append(action["eval_cases"]["normal"][0])
    assert "listed more than once" in errors_for(action)


# --- command line ------------------------------------------------------------------

def test_cli_exit_codes(action, tmp_path, capsys):
    good = tmp_path / "good.yaml"
    good.write_text(yaml.safe_dump(action), encoding="utf-8")
    action["category"] = "bidding"
    bad = tmp_path / "bad.yaml"
    bad.write_text(yaml.safe_dump(action), encoding="utf-8")

    assert main([str(good)]) == 0
    assert main([str(good), str(bad)]) == 1
    assert "INVALID" in capsys.readouterr().out
    assert main([str(tmp_path / "missing.yaml")]) == 1
    assert main([]) == 2

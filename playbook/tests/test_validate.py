"""Tests for playbook/validate.py and playbook/schema/action.schema.json."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

from playbook.validate import SCHEMA_PATH, expression_names, main, validate_action

EXAMPLE = Path(__file__).resolve().parents[1] / "schema" / "examples" / "budget-pacing.example.yaml"


@pytest.fixture()
def action() -> dict:
    return yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))


def errors_for(doc: dict) -> str:
    return "\n".join(validate_action(doc))


def test_schema_is_valid_draft_2020_12():
    Draft202012Validator.check_schema(json.loads(SCHEMA_PATH.read_text(encoding="utf-8")))


def test_budget_pacing_example_is_valid(action):
    assert validate_action(action) == []


def test_example_is_not_promoted(action):
    assert action["status"] == "draft"
    assert not (Path(__file__).resolve().parents[1] / "actions").exists()


def test_uncalibrated_parameter_default_may_be_null(action):
    assert action["trigger"]["parameters"]["tolerance"]["default"] is None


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


def test_house_policy_parameter_needs_ref(action):
    action["trigger"]["parameters"]["tolerance"] = {"source": "house_policy", "default": None}
    assert "'ref' is a required property" in errors_for(action)
    action["trigger"]["parameters"]["tolerance"]["ref"] = "pacing.tolerance"
    assert validate_action(action) == []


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
    action["trigger"]["condition"] += " + buffer"
    assert "'buffer' is not a declared input or parameter" in errors_for(action)


def test_exclusion_may_only_use_declared_names(action):
    action["exclusions"][0]["condition"] = "not has_budget"
    assert "exclusions/0/condition: 'has_budget'" in errors_for(action)


@pytest.mark.parametrize(
    "expr",
    [
        "max(mtd_spend, monthly_budget) > 0",
        "mtd_spend.real > 0",
        "__import__('os')",
        "mtd_spend > 'high'",
        "has_fixed_budget == True",
        "mtd_spend ** 2 > 0",
        "mtd_spend >",
    ],
)
def test_condition_rejects_unsafe_or_invalid_expressions(action, expr):
    action["trigger"]["condition"] = expr
    assert "trigger/condition" in errors_for(action)


def test_expression_names():
    assert expression_names("a / b > (c / d) + t and not e") == {"a", "b", "c", "d", "t", "e"}


def test_unused_input_is_rejected(action):
    action["trigger"]["inputs"].append({"name": "clicks", "type": "integer", "source": "warehouse"})
    assert "'clicks' is not used" in errors_for(action)


def test_parameter_must_be_used_by_condition(action):
    action["trigger"]["parameters"]["buffer"] = {"source": "account_calibrated", "default": None}
    assert "trigger/parameters: 'buffer' is not used" in errors_for(action)


def test_duplicate_input_is_rejected(action):
    action["trigger"]["inputs"].append(copy.deepcopy(action["trigger"]["inputs"][0]))
    assert "duplicate input 'mtd_spend'" in errors_for(action)


def test_input_and_parameter_names_must_differ(action):
    action["trigger"]["parameters"]["mtd_spend"] = {"source": "account_calibrated", "default": None}
    assert "'mtd_spend' is both an input and a parameter" in errors_for(action)


def test_duplicate_exclusion_id_is_rejected(action):
    action["exclusions"][1]["id"] = action["exclusions"][0]["id"]
    assert "duplicate id 'no_fixed_budget'" in errors_for(action)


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

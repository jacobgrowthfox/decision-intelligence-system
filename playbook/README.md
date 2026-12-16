# playbook/

**Status:** partly implemented. The action schema and validator exist; no actions are promoted and the promotion gate is not written yet.
**Architecture layer:** Playbook store, plus the promotion gate (see [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md#promotion-gate)).

Purpose: the executable, versioned action library and its prerequisite (dependency) graphs. Actions are compiled from reviewed candidates in `knowledge-base/candidate-actions/` and only the promotion gate writes to `actions/`. No other runtime code reads `knowledge-base/`.

Planned contents (per [docs/PROPOSED_LAYOUT.md](../docs/PROPOSED_LAYOUT.md)):

- `schema/`: JSON Schema for actions and dependency graphs
- `actions/`: one YAML per promoted action, with a typed trigger
- `dependencies/`: prerequisite graphs
- `promote.py`: the promotion gate
- `tests/`

## What exists now

- `schema/action.schema.json`: JSON Schema (draft 2020-12) for one action:
  - `category`: setup, spend, creative or audiences.
  - `channel`: `google_ads` campaign types, or `meta_ads` campaign objectives.
  - `trigger`: typed inputs, a list of conditions (each condition that holds is its own finding), parameters, scope and an optional `window_days`.
  - `exclusions`, `safeguards` (`human_approval` and `no_automatic_mutation` are mandatory), `provenance` and `eval_cases`.
- `schema/examples/`: two drafts, not promoted actions:
  - `budget-pacing.example.yaml`, from `cand-PPDBldQMWc0-budget-pacing`.
  - `daily-budget-underspend.example.yaml`, from `cand-57dmkmi9vmE-daily-budget-not-spent`.
- `validate.py`: the schema check plus cross-field rules (see below).
- `policy/house_policy.yaml` and `policy.py`: GrowthFox house-policy values (operational policy, not expert claims), their loader, validator and ref resolver (ADR 0004). An unset value resolves to `None`, so the action emits `unknown`. Check with `python -m playbook.policy`.
- `tests/`: validator tests, and a guard that no code references `knowledge-base/` except the future `promote.py`.

## Rules the schema and validator enforce

- **No threshold numbers in actions.** Each parameter lists the layers its value resolves through, always in this order:
  1. `house_policy`: versioned GrowthFox operational policy, labelled as policy and not as expert consensus.
  2. `account_calibrated`: refined from the account's own history once `min_history_days` is defined and met.
  3. `client_profile`: an explicit client override.

  The last layer that supplies a value wins. If none does, the action emits `unknown`.
- **Alert tolerance is not permission to spend.** An input with `role: approved_limit` (such as the approved spend ceiling) needs its own condition. It can never appear in an expression with an `alert_sensitivity` parameter.
- **The basis is always shown.** Actions with parameters must carry a `show_parameter_basis` safeguard, so each finding states which layer supplied its values.
- **Expressions are restricted.** Only declared inputs and parameters, arithmetic, comparisons, and/or/not and number literals are allowed. They are parsed, never run, by the validator.
- **Eval cases** must cover normal, missing or stale, and contradictory data. Whether the files exist is checked at promotion, not here.

Validate files with:

```bash
python -m playbook.validate playbook/schema/examples/*.yaml
```

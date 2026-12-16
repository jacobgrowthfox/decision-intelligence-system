# 0004. House-policy values

- Status: accepted
- Date: 2026-12-16

## Context

ADR 0002 makes `house_policy` the first layer every parameter resolves through, and says house-policy values need a versioned store and an owner. The draft actions already point to refs such as `budget_pacing.alert_tolerance`, but no store existed, so every ref was unresolved. The research does not support specific numbers, and hard rule 3 forbids inventing them. The values have to be chosen by someone accountable and labelled as what they are.

## Decision

1. **Where they live.** All house-policy values are in one file, `playbook/policy/house_policy.yaml`, under `values`. A `house_policy` ref in an action is the dotted path to an entry (`budget_pacing.alert_tolerance`). `playbook/policy.py` loads and validates the file and resolves a ref to its value. A ref that is not in the file is an error. A `null` value resolves to `None`, and the action emits `unknown`.
2. **Who owns them.** GrowthFox owns the file (`owner: GrowthFox`). Each value is chosen by the owner (`decided_by: owner`) and records when (`decided_on`), why (`reason`, when one was given) and, if it came from an earlier constant, where from (`informed_by`). Nobody else, and no tool or model, fills in a value.
3. **What they are.** These values are GrowthFox operational policy, not expert claims or expert consensus. The file says so, the validator requires it to say so, and the app labels them "GrowthFox policy". `informed_by` is provenance only: it is not evidence.
4. **Units.** Percentages are stored as fractions, and the validator keeps every `fraction_*` unit between 0 and 1. Whole-number units (`days`, `count`) must be whole numbers. Money gates kept from the MVP are absolute amounts in the account currency and are marked as such.
5. **Calibration.** For a value an action uses, `account_calibration` records whether the account-calibrated layer may refine it and how much history it needs (`min_history_days`). When it is not allowed, `min_history_days` stays `null`, and the tests check that the actions agree.
6. **Versioning.** The file has one semantic `version` and a `status` (`draft`, `active`, `superseded`). Changing, adding or removing any value means a new version: patch for a description fix, minor for a new key, major for a changed or removed value. A recommendation can then say which policy version produced its tolerance. The file is changed only through a reviewed pull request.
7. **Not runtime research.** Nothing in this file is read from, or written to, the research knowledge base.

## Consequences

- The three refs used by the draft actions now resolve. Version 0.1.0 sets `budget_pacing.alert_tolerance` to 15%, `daily_budget_underspend.underspend_tolerance` to 30% and `daily_budget_underspend.negligible_lost_share` to 10%. Account calibration is not allowed for any of them yet.
- The MVP thresholds listed in `docs/mvp-integration.md` (`spendWatchMin`, `SPEND_SCAN`, `SEGMENT_SCAN`, `SETUP_SCAN`, `SETUP_PILOT`) are recorded under `spend_watch`, `spend_scan`, `segment_scan`, `setup_scan` and `setup_pilot`. No playbook action uses them yet. They are there so the future actions resolve them instead of hard-coding them. Spend-Watch changes from absolute per-client amounts to a multiple of the client's cost-per-outcome ceiling.
- The recommendation examples in `delivery/schema/examples/` were written before these values existed and show illustrative tolerances. They are not updated by this decision.

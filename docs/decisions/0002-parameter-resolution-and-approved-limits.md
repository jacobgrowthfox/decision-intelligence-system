# 0002. Parameter resolution and approved limits

- Status: accepted
- Date: 2026-12-16

## Context

Triggers need tolerances, for example how far ahead of plan spend may run before a review task is raised. The research does not support specific values, and hard rule 3 forbids inventing them. A tolerance must also never be read as permission to spend past what the client approved.

## Decision

1. **Actions hold no threshold numbers.** Each parameter lists the layers its value resolves through, always in this order:
   1. `house_policy`: a versioned GrowthFox operational default, labelled as policy, not expert consensus;
   2. `account_calibrated`: refined from the account's own history once enough data exists (`min_history_days`);
   3. `client_profile`: an explicit client override.

   The last layer that supplies a value wins. If none does, the action emits `unknown`.
2. **Every finding states the basis of its values.** Actions with parameters carry a `show_parameter_basis` safeguard.
3. **Approved limits are separate.** An input with `role: approved_limit`, such as the approved monthly spend ceiling, is checked in its own condition and can never appear in an expression with an `alert_sensitivity` parameter. `playbook/validate.py` enforces this.
4. **Pacing is judged against the intended schedule.** Budget pacing compares spend with a planned schedule (promotions, weekday pattern, seasonality) and forecasts period-end spend, falling back to a linear schedule only when no pattern is known, and saying so.

## Consequences

- House-policy values need a versioned store and an owner. They will come from porting the policy pilot.
- The account-calibrated layer stays off until `min_history_days` is defined for each parameter.

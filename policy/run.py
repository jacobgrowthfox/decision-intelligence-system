"""Run house-policy checks for a case and print a report Paid Fox must quote.

Usage:
    python policy/run.py path/to/case.yaml

A case file names the client (a folder under policy/clients/) and lists checks:

    client: hue-therapy
    economics:            # optional: case-specific values that override the profile
      cpa_ceiling: 450
    outcome:              # optional: e.g. verification now available
      verification_available: true
      lag_days: 14
    checks:
      - type: rate_check
        base_events: 42
        base_trials: 356
        obs_events: 9
        obs_trials: 48
      - type: cost_decomposition
        base: {cost: 1000, clicks: 40, outcomes: 6}
        obs:  {cost: 1300, clicks: 40, outcomes: 4}
      - type: zero_outcome_stop
        total_spend: 900
        matured_spend: 0
        outcomes_matured: 0
        daily_spend: 150
        days_elapsed: 6
        lag_days: 14
      - type: incremental            # cpa or roas comes from the client's business model
        base: {spend: 4000, outcomes: 10, days: 28}
        test: {spend: 5000, outcomes: 14, days: 28}
      - type: review_point
        base_rate: 0.12
        obs_rate: 0.18
        trials_so_far: 50
        trials_per_day: 5
      - type: default_spend
        periods:
          - {name: P1, days: 30, spend: 3000, outcomes: 30}

Case files contain one decision's inputs; keep them outside this repository.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import checks  # noqa: E402


def run_case(case: dict) -> list[dict]:
    resolved = checks.resolve_policy(case["client"])
    policy, profile = resolved["policy"], resolved["profile"]
    econ = {**(profile.get("economics") or {}), **(case.get("economics") or {})}
    # A case may state facts that differ from the profile (e.g. verification now exists).
    profile = {**profile, "outcome": {**(profile.get("outcome") or {}), **(case.get("outcome") or {})}}
    labels = policy["evidence_labels"]
    roas = profile.get("business_model") == "ecommerce"
    target_type = "roas" if roas else "cpa"
    target = econ.get("roas_floor") if roas else econ.get("cpa_ceiling")

    out = [{"check": "policy", "say": (
        f"Policy {policy['version']}; presets applied: {', '.join(resolved['presets']) or 'none'}; "
        f"target: {target_type} {target}." +
        ("" if (profile.get("outcome") or {}).get("verification_available") else
         f" Outcomes are the proxy '{profile['outcome'].get('proxy')}', not verified "
         f"'{profile['outcome'].get('primary')}'.")
    )}]

    for c in case.get("checks", []):
        t = c["type"]
        if t == "rate_check":
            out.append(checks.rate_check(c["base_events"], c["base_trials"], c["obs_events"],
                                         c["obs_trials"], labels, c.get("higher_is_better", True)))
        elif t == "cost_decomposition":
            out.append(checks.cost_decomposition(c["base"], c["obs"], labels))
        elif t == "zero_outcome_stop":
            if target is None:
                raise SystemExit("zero_outcome_stop needs a cpa_ceiling (profile or case economics)")
            out.append(checks.zero_outcome_stop(
                c["total_spend"], c["matured_spend"], c["outcomes_matured"], target,
                policy["stop_rule"]["zero_outcome_spend_multiple"], c.get("daily_spend"),
                c.get("days_elapsed"), c.get("lag_days", (profile.get("outcome") or {}).get("lag_days"))))
        elif t == "incremental":
            if target is None:
                raise SystemExit("incremental needs a target (profile or case economics)")
            out.append(checks.incremental(c["base"], c["test"], labels, target_type, target))
        elif t == "review_point":
            out.append(checks.review_point(c["base_rate"], c["obs_rate"], c["trials_so_far"],
                                           c["trials_per_day"], policy["review_point"]["target_p"]))
        elif t == "default_spend":
            if target is None:
                raise SystemExit("default_spend needs a target (profile or case economics)")
            out.append(checks.default_spend(c["periods"], target_type, target,
                                            policy["default_spend"]["min_period_days"],
                                            policy["budget_step"]["max_step_pct"], labels))
        else:
            raise SystemExit(f"unknown check type: {t}")
    return out


def main(argv: list[str]) -> int:
    import yaml

    if len(argv) != 2:
        print(__doc__)
        return 2
    with open(argv[1], encoding="utf-8") as fh:
        case = yaml.safe_load(fh)
    print("## Policy checks (quote these; do not recompute differently)\n")
    for r in run_case(case):
        print(f"- **{r['check']}**: {r['say']}")
    print("\nRequired answer fields: direction, volume_effect, decision_changes_if, spend_level, "
          "and for any hold: exit metric, value, expected date, action if met / not met.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

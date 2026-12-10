"""GrowthFox house-policy checks.

Deterministic calculations that Paid Fox must run (or be given) before it writes a
recommendation. No judgement lives here: only arithmetic and the thresholds in
thresholds.yaml / presets.yaml / clients/<id>/profile.yaml.

Standard library only. PyYAML is used if installed; otherwise the built-in miniyaml reader.
Run the tests with:  python -m unittest discover policy/tests
"""

from __future__ import annotations

import copy
import math
from pathlib import Path

POLICY_DIR = Path(__file__).resolve().parent


# --------------------------------------------------------------------------------------
# Loading and resolving policy
# --------------------------------------------------------------------------------------

def load_yaml_text(text: str):
    """Parse YAML with PyYAML if installed, otherwise with the built-in miniyaml reader."""
    try:
        import yaml
    except ModuleNotFoundError:
        import miniyaml
        return miniyaml.loads(text)
    return yaml.safe_load(text)


def _load_yaml(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return load_yaml_text(fh.read()) or {}


def _deep_merge(base: dict, extra: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in (extra or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def select_presets(profile: dict, thresholds: dict) -> list[str]:
    """Pick presets from the profile's facts. Never by client name."""
    names = []
    model = profile.get("business_model")
    if model in ("lead_gen", "ecommerce"):
        names.append(model)
    per_month = (profile.get("computed") or {}).get("outcomes_per_month")
    if per_month is not None and per_month < thresholds["low_volume_outcomes_per_month"]:
        names.append("low_volume")
    stage = profile.get("lifecycle_stage")
    if stage in ("establish_baseline", "scale"):
        names.append(stage)
    return names


def resolve_policy(client_id: str | None = None, policy_dir: Path = POLICY_DIR,
                   profile: dict | None = None) -> dict:
    """House defaults -> presets (in order) -> client overrides.

    Pass a client_id with a folder under clients/, or an inline profile dict (same
    fields as a profile.yaml) for a business that has no folder yet.
    """
    thresholds = _load_yaml(policy_dir / "thresholds.yaml")
    presets = _load_yaml(policy_dir / "presets.yaml")["presets"]
    if profile is None:
        profile = _load_yaml(policy_dir / "clients" / client_id / "profile.yaml")
    applied = select_presets(profile, thresholds)
    policy = copy.deepcopy(thresholds)
    for name in applied:
        policy = _deep_merge(policy, presets[name].get("overrides", {}))
    policy = _deep_merge(policy, profile.get("overrides", {}))
    return {"policy": policy, "presets": applied, "profile": profile,
            "preset_details": {n: presets[n] for n in applied}}


def default_thresholds(policy_dir: Path = POLICY_DIR) -> dict:
    return _load_yaml(policy_dir / "thresholds.yaml")


# --------------------------------------------------------------------------------------
# Probability helpers
# --------------------------------------------------------------------------------------

def poisson_cdf(lam: float, k: int) -> float:
    """P(X <= k) for X ~ Poisson(lam)."""
    if k < 0:
        return 0.0
    term = math.exp(-lam)
    total = term
    for i in range(1, k + 1):
        term *= lam / i
        total += term
    return min(1.0, total)


def poisson_sf(lam: float, k: int) -> float:
    """P(X >= k) for X ~ Poisson(lam)."""
    return 1.0 - poisson_cdf(lam, k - 1)


def binom_sf(n: int, p: float, k: int) -> float:
    """P(X >= k) for X ~ Binomial(n, p)."""
    return sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(max(k, 0), n + 1))


def evidence_label(p: float, direction: str, labels: dict) -> str:
    """Map a one-sided p to the fixed vocabulary. direction is 'better' or 'worse'."""
    if p < labels["clear_below"]:
        return f"clearly {direction}"
    if p < labels["leans_below"]:
        return f"leans {direction}"
    return "consistent with normal variation"


# --------------------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------------------

def rate_check(base_events: float, base_trials: float, obs_events: int, obs_trials: float,
               labels: dict, higher_is_better: bool = True) -> dict:
    """Is the observed rate different from the baseline rate?

    events/trials can be outcomes/clicks (conversion rate) or outcomes/days.
    """
    rate = base_events / base_trials
    expected = obs_trials * rate
    p, moved, used = _count_p(expected, obs_events)
    better = (moved == "up") == higher_is_better
    label = evidence_label(p, "better" if better else "worse", labels)
    note = (f" Fractional count {obs_events:g} tested conservatively as {used}."
            if used != obs_events else "")
    return {
        "check": "rate_check",
        "baseline_rate": rate,
        "observed_rate": obs_events / obs_trials if obs_trials else None,
        "expected": expected,
        "observed": obs_events,
        "p": p,
        "label": label,
        "say": f"Expected {expected:.1f} at the baseline rate, observed {obs_events:g} "
               f"(p = {p:.2f}): {label}.{note}",
    }


def _count_p(expected: float, observed: float) -> tuple[float, str, int]:
    """One-sided Poisson p for an observed count, allowing attributed fractions.

    A fractional count is rounded in the direction that makes p larger (conservative):
    down when testing for "more than expected", up when testing for "fewer".
    """
    if observed >= expected:
        k = math.floor(observed)
        return poisson_sf(expected, k), "up", k
    k = math.ceil(observed)
    return poisson_cdf(expected, k), "down", k


def cost_decomposition(base: dict, obs: dict, labels: dict) -> dict:
    """Split a change in cost per outcome into click price and outcomes per click.

    base/obs: {"cost": .., "clicks": .., "outcomes": ..}
    """
    cpc_b, cpc_o = base["cost"] / base["clicks"], obs["cost"] / obs["clicks"]
    rate_b, rate_o = base["outcomes"] / base["clicks"], obs["outcomes"] / obs["clicks"]
    cpo_b = base["cost"] / base["outcomes"] if base["outcomes"] else None
    cpo_o = obs["cost"] / obs["outcomes"] if obs["outcomes"] else None
    cpc_factor = cpc_o / cpc_b
    rate_factor = rate_b / rate_o if rate_o else None  # >1 means outcomes per click fell
    rc = rate_check(base["outcomes"], base["clicks"], obs["outcomes"], obs["clicks"], labels)
    return {
        "check": "cost_decomposition",
        "cpc": (cpc_b, cpc_o),
        "cpc_factor": cpc_factor,
        "outcomes_per_click": (rate_b, rate_o),
        "rate_cost_factor": rate_factor,
        "cost_per_outcome": (cpo_b, cpo_o),
        "total_factor": (cpo_o / cpo_b) if (cpo_b and cpo_o) else None,
        "rate_check": rc,
        "say": _decomp_say(cpc_factor, rate_factor, rc),
    }


def _decomp_say(cpc_factor, rate_factor, rc) -> str:
    if not rate_factor:
        return f"Click price x{cpc_factor:.2f} (measured price, established); no outcomes observed."
    rate_part = f"outcomes per click contribute x{rate_factor:.2f} ({rc['label']}, p = {rc['p']:.2f})"
    rate_real = rc["label"].startswith("clearly")
    bigger = "click price" if abs(math.log(cpc_factor)) >= abs(math.log(rate_factor)) else "outcomes per click"
    if rate_real:
        verdict = f"Both parts are established; the larger is {bigger}."
    elif abs(math.log(cpc_factor)) > 0.05:
        verdict = ("The click-price part is established (a measured price); the outcomes-per-click "
                   "part is not, so treat click price as the main explained cause.")
    else:
        verdict = "Click price barely moved, so it is ruled out; the outcomes-per-click part is not established."
    return f"Click price x{cpc_factor:.2f} (measured price); {rate_part}. {verdict}"


def zero_outcome_stop(total_spend: float, matured_spend: float, outcomes_matured: int,
                      ceiling: float, multiple: float, daily_spend: float | None = None,
                      days_elapsed: int | None = None, lag_days: int | None = None) -> dict:
    """Has the campaign spent enough with zero outcomes to stop it?

    Only matured spend (outcome lag has passed) counts. If the true cost per outcome
    were exactly the ceiling, P(0 outcomes) after spending S is exp(-S / ceiling).
    """
    stop_at = multiple * ceiling
    p_zero_now = math.exp(-matured_spend / ceiling)
    result = {
        "check": "zero_outcome_stop",
        "stop_at_matured_spend": stop_at,
        "p_zero_if_cost_at_ceiling": p_zero_now,
        "outcomes_matured": outcomes_matured,
    }
    if outcomes_matured > 0:
        result["decision"] = "not applicable: outcomes recorded"
    elif matured_spend >= stop_at:
        result["decision"] = "stop"
    else:
        result["decision"] = "continue"
    if daily_spend and days_elapsed is not None:
        day_spend_reached = math.ceil(stop_at / daily_spend)
        result["day_stop_spend_reached"] = day_spend_reached
        if lag_days is not None:
            result["day_stop_spend_matured"] = day_spend_reached + lag_days
    pending = total_spend - matured_spend
    p_zero_total = math.exp(-total_spend / ceiling)
    result["p_zero_total_if_complete"] = p_zero_total
    if matured_spend <= 0:
        evidence = ("No spend has matured yet, so zero outcomes is not evidence either way. "
                    f"Even if all {total_spend:,.0f} had matured with zero outcomes, that would "
                    f"happen {p_zero_total:.0%} of the time at the ceiling.")
    else:
        evidence = (f"If cost were at the ceiling, zero outcomes on the matured spend would "
                    f"happen {p_zero_now:.0%} of the time.")
    result["say"] = (
        f"Matured spend {matured_spend:,.0f} of the {stop_at:,.0f} stop point "
        f"({multiple:g} x ceiling); {pending:,.0f} is still inside the outcome lag. "
        f"{evidence} Decision: {result['decision']}."
    )
    if "day_stop_spend_matured" in result:
        result["say"] += (f" Stop point spend reached on day {result['day_stop_spend_reached']}, "
                          f"matured on day {result['day_stop_spend_matured']}.")
    return result


def incremental(base: dict, test: dict, labels: dict, target_type: str, target: float) -> dict:
    """Judge a higher spend level on what the EXTRA spend bought.

    base/test: {"spend": .., "outcomes": .., "days": .., "value": optional revenue}
    target_type: "cpa" (target = ceiling) or "roas" (target = floor).
    """
    d_spend = test["spend"] - base["spend"]
    d_out = test["outcomes"] - base["outcomes"]
    # Was there an uplift in outcomes per day at all? Binomial split of the total.
    n = int(round(base["outcomes"] + test["outcomes"]))
    share = test["days"] / (base["days"] + test["days"])
    p_uplift = binom_sf(n, share, int(round(test["outcomes"]))) if n else 1.0
    uplift_label = evidence_label(p_uplift, "better", labels) if d_out > 0 else "no uplift"

    res = {"check": "incremental", "extra_spend": d_spend, "extra_outcomes": d_out,
           "p_uplift": p_uplift, "uplift_label": uplift_label}
    if target_type == "cpa":
        avg_test = test["spend"] / test["outcomes"] if test["outcomes"] else None
        marginal = d_spend / d_out if d_out > 0 else None
        meets = marginal is not None and marginal <= target
        res.update(average_cost_test=avg_test, marginal_cost=marginal, meets_target=meets)
        marginal_txt = (f"{marginal:,.0f} per extra outcome vs ceiling {target:,.0f}"
                        if marginal else "no extra outcomes")
    else:
        d_val = test["value"] - base["value"]
        marginal = d_val / d_spend if d_spend else None
        meets = marginal is not None and marginal >= target
        res.update(average_roas_test=test["value"] / test["spend"], marginal_roas=marginal,
                   meets_target=meets, extra_value=d_val)
        marginal_txt = f"marginal ROAS {marginal:.2f} vs floor {target:.2f}"

    real_uplift = uplift_label.startswith(("clearly", "leans"))
    if d_out <= 0 or not meets:
        res["decision"] = "return to lower level"
    elif real_uplift:
        res["decision"] = "keep higher level"
    else:
        # Within the target but not yet distinguishable from noise. Low-volume accounts
        # rarely reach a clear uplift in one period, so reverting here would block growth.
        res["decision"] = ("inconclusive within target: keep (or re-test) the higher level "
                           "within the cap and review at the operating checkpoint")
    per_day_out = d_out / test["days"] if test["days"] else 0
    res["volume_effect_if_lower"] = (
        f"about {max(d_out, 0):g} fewer outcomes per {test['days']:g} days "
        f"({per_day_out:.2f}/day)" + ("" if real_uplift else ", possibly none")
    )
    res["say"] = (f"Extra spend {d_spend:,.0f} bought {d_out:+g} outcomes "
                  f"(uplift {uplift_label}, p = {p_uplift:.2f}); {marginal_txt}. "
                  f"Decision: {res['decision']}. Volume at the lower level: "
                  f"{res['volume_effect_if_lower']}.")
    return res


def smallest_sample(base_rate: float, obs_rate: float, target_p: float,
                    max_trials: int = 100_000) -> int | None:
    """Trials needed before the currently observed rate, if it holds, would be 'clear'."""
    if obs_rate == base_rate:
        return None
    def p_at(n):
        expected = n * base_rate
        k = int(round(n * obs_rate))
        return poisson_sf(expected, k) if obs_rate > base_rate else poisson_cdf(expected, k)

    # Counts are whole numbers, so p jumps around; require it to stay below the
    # target for a run of `stable` consecutive sample sizes.
    stable = 20
    run = 0
    for n in range(1, max_trials + 1):
        run = run + 1 if p_at(n) < target_p else 0
        if run == stable:
            return n - stable + 1
    return None


def review_point(base_rate: float, obs_rate: float, trials_so_far: float,
                 trials_per_day: float | None, target_p: float,
                 checkpoint_days: int = 28, days_elapsed: int | None = None) -> dict:
    """When to review a hold.

    Reports the statistical sample, but the review happens at the OPERATING CHECKPOINT:
    whichever comes first of that sample or `checkpoint_days` from the start. If the
    difference is still not clear at the checkpoint, treat it as no material change and
    decide on the economics (verified cost against the ceiling).
    """
    n = smallest_sample(base_rate, obs_rate, target_p)
    elapsed_txt = "" if days_elapsed is None else f" ({days_elapsed} days in so far)"
    if n is None:
        return {"check": "review_point", "trials_needed": None,
                "checkpoint_days": checkpoint_days,
                "say": f"No difference to confirm; review at the operating checkpoint, "
                       f"day {checkpoint_days}{elapsed_txt}."}
    remaining = max(n - trials_so_far, 0)
    days = math.ceil(remaining / trials_per_day) if trials_per_day else None
    if days is None:
        pace = "pace unknown"
        checkpoint = checkpoint_days
    else:
        pace = f"roughly {days} more days at the current pace"
        stat_day = (days_elapsed or 0) + days
        checkpoint = min(stat_day, checkpoint_days) if (days_elapsed or 0) < checkpoint_days \
            else (days_elapsed or 0)
    already = remaining == 0
    stat_txt = ("the sample is already large enough to judge"
                if already else f"about {n} trials would make it clear ({remaining:.0f} more, {pace})")
    return {"check": "review_point", "trials_needed": n, "trials_remaining": remaining,
            "days_remaining": days, "checkpoint_day": checkpoint,
            "say": f"If the current rate holds, {stat_txt}. " + (
                f"Operating checkpoint reached now{elapsed_txt}: the difference is not clear, so "
                f"treat it as no material change and decide on the economics."
                if (days_elapsed is not None and checkpoint <= days_elapsed and not already) else
                (f"Operating checkpoint: day {checkpoint}{elapsed_txt}." if days_elapsed is not None
                 else f"Operating checkpoint: in about {checkpoint} days (pass days_elapsed for a day number).")
                + " If the difference is not clear by then, treat it as no material change and "
                  "decide on the economics.")}


def default_spend(periods: list[dict], target_type: str, target: float,
                  min_days: int, step_pct: float, labels: dict | None = None) -> dict:
    """Propose a starting daily spend when none is supplied.

    periods: [{"name", "days", "spend", "outcomes", "value"(roas only)}]
    Picks the best-efficiency sustained period that met the target, then checks the
    marginal result of each move to a higher spend level.
    """
    sustained = [p for p in periods if p["days"] >= min_days]

    def eff(p):
        return (p["value"] / p["spend"]) if target_type == "roas" else (p["spend"] / p["outcomes"])

    def meets(p):
        return eff(p) >= target if target_type == "roas" else eff(p) <= target

    ok = [p for p in sustained if p["outcomes"] and meets(p)]
    by_level = sorted(sustained, key=lambda p: p["spend"] / p["days"])
    steps = []
    for lo, hi in zip(by_level, by_level[1:]):
        lo_d = {k: lo[k] / lo["days"] for k in ("spend", "outcomes")}
        hi_d = {k: hi[k] / hi["days"] for k in ("spend", "outcomes")}
        d_spend = hi_d["spend"] - lo_d["spend"]
        if target_type == "roas":
            d_val = hi["value"] / hi["days"] - lo["value"] / lo["days"]
            m = d_val / d_spend
            m_ok = m >= target
        else:
            d_out = hi_d["outcomes"] - lo_d["outcomes"]
            m = d_spend / d_out if d_out > 0 else None
            m_ok = m is not None and m <= target
        steps.append({"from": lo["name"], "to": hi["name"], "marginal": m, "meets_target": m_ok})

    if not ok:
        return {"check": "default_spend", "proposal": None, "steps": steps,
                "say": "No sustained period met the target; propose a capped test, not a level."}
    best = max(ok, key=eff) if target_type == "roas" else min(ok, key=eff)
    daily = best["spend"] / best["days"]
    return {
        "check": "default_spend",
        "proposal_daily": daily,
        "from_period": best["name"],
        "next_step_daily": daily * (1 + step_pct / 100),
        "steps": steps,
        "say": (f"Propose {daily:,.2f}/day (period {best['name']}), subject to approval; "
                f"next step {daily * (1 + step_pct / 100):,.2f}/day only if that step's marginal "
                f"result meets the target. Marginal results between historical levels: "
                + "; ".join(f"{s['from']}->{s['to']} "
                            f"{'n/a' if s['marginal'] is None else format(s['marginal'], ',.2f')}"
                            f" ({'meets' if s['meets_target'] else 'misses'})" for s in steps)
                + "."),
    }


def segment_check(segment: dict, campaign: dict, n_segments: int, labels: dict,
                  small_lever_share: float = 0.10, tiny_reach_impressions_per_day: float = 10,
                  higher_is_better: bool = True) -> dict:
    """Is one segment (keyword, audience, device...) really different from the rest?

    Compares the segment with the REST OF THE CAMPAIGN (campaign minus segment), never
    with another small segment. Adjusts for picking the best or worst of n segments,
    and reports how big the lever is.

    segment/campaign: {"clicks", "outcomes", "cost", optional "impressions", "days"}
    """
    rest_clicks = campaign["clicks"] - segment["clicks"]
    rest_out = campaign["outcomes"] - segment["outcomes"]
    rate = rest_out / rest_clicks
    expected = segment["clicks"] * rate
    p, moved, used = _count_p(expected, segment["outcomes"])
    p_adj = 1 - (1 - p) ** max(n_segments, 1)   # chance at least one of n looks this extreme
    better = (moved == "up") == higher_is_better
    direction = "better" if better else "worse"
    label_single = evidence_label(p, direction, labels)
    label_adj = evidence_label(p_adj, direction, labels)
    share = segment["cost"] / campaign["cost"] if campaign.get("cost") else None
    days = segment.get("days")
    per_day = segment["cost"] / days if days else None
    flags = []
    if share is not None and share < small_lever_share:
        flags.append(f"small lever: {share:.0%} of spend"
                     + (f", about {per_day:,.0f}/day" if per_day else ""))
    if segment.get("impressions") is not None and days:
        ipd = segment["impressions"] / days
        if ipd < tiny_reach_impressions_per_day:
            flags.append(f"tiny reach: about {ipd:.0f} impressions/day, so volume is limited by "
                         f"searches, not budget; more budget will not scale it")
    note = (f" Fractional count {segment['outcomes']:g} tested conservatively as {used}."
            if used != segment["outcomes"] else "")
    return {
        "check": "segment_check", "expected": expected, "p": p, "p_adjusted": p_adj,
        "label": label_adj, "label_unadjusted": label_single, "flags": flags,
        "say": (f"Against the rest of the campaign: expected {expected:.1f}, observed "
                f"{segment['outcomes']:g} (p = {p:.3f}, {label_single} on its own). As the "
                f"best/worst of {n_segments} segments: p = {p_adj:.2f}, {label_adj}."
                f"{note} " + (" ".join(f.capitalize() + "." for f in flags))).strip(),
    }


def volume_change(current_daily: float, new_daily: float, outcomes: float, days: float,
                  lost_is_budget: float | None = None, budget_limited_above: float = 0.10) -> dict:
    """Estimated outcome change from changing the daily spend (labelled estimate).

    Proportional to the spend change at the current rate. When cutting, the loss can be
    smaller than proportional if the dropped clicks were the weakest; when the campaign
    is budget-limited, expect close to proportional.
    """
    ratio = new_daily / current_daily
    per_28 = outcomes / days * 28
    new_per_28 = per_28 * ratio
    delta = new_per_28 - per_28
    spend_delta_28 = (new_daily - current_daily) * 28
    if ratio < 1:
        if lost_is_budget is not None and lost_is_budget > budget_limited_above:
            shape = "the campaign is budget-limited, so expect close to proportional"
        else:
            shape = "the loss may be somewhat smaller if the dropped clicks were the weakest"
    else:
        shape = "an increase may add less than proportional (extra clicks tend to cost more)"
    return {"check": "volume_change", "outcomes_per_28_days": per_28,
            "new_outcomes_per_28_days": new_per_28, "change_per_28_days": delta,
            "spend_change_per_28_days": spend_delta_28,
            "say": (f"Estimate: {per_28:.1f} -> {new_per_28:.1f} outcomes per 28 days "
                    f"({delta:+.1f}) for {spend_delta_28:+,.0f} spend per 28 days; {shape}.")}

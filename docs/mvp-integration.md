# Connecting the GrowthFox MVP

How the GrowthFox MVP, a separate app, adopts this system's recommendations. The contract is `delivery/schema/recommendation.schema.json` (ADR 0003). This page maps the MVP's current recommendation fields and rules onto it.

This page describes the MVP artifact as read on 2026-12-16 (version `1796907662-b4d5`). Re-check the rule list before acting on it.

## Division of work

| Job | MVP today | Target |
|---|---|---|
| Thresholds | Constants in `engine/*.js` (`spendWatchMin`, `SPEND_SCAN`, `SETUP_PILOT`, ...) | House policy, account calibration, client overrides (ADR 0002) |
| Detecting | `engine/scans.js`, `engine/period-findings.js`, `engine/rules.js` | `engine/` detectors over BigQuery marts |
| Deciding what to recommend | The same JS rules | Promoted playbook actions plus `playbook/dependencies/` |
| Numbers, impact, confidence | Computed in JS and written into the prose | Engine tool results, carried as `figures` |
| Prose | Template strings | LLM, constrained by number tracing |
| Showing, ranking, approving | MVP UI | MVP UI, unchanged in role |
| Recording decisions | Local UI state | `decision` on the recommendation, then outcome memory |

The MVP keeps its UI, foxes, ranking and layout. It stops adding detection logic.

## Field mapping

| MVP field | Contract field | Note |
|---|---|---|
| `id` | `id` | Stable per account, action and target: `rec-<account>-<action>-<target>` |
| `area` | `action.category` | Same four values |
| `kind` (`cut`, `budget`, `bid`, `negative`, ...) | `action.change_type` | `cut` becomes `pause` or `budget_change` |
| `platform` (`gads`, `meta`) | `action.platform` | `google_ads`, `meta_ads` |
| `campaign` | `target` | Adds level and platform entity ID |
| `title`, `headline`, `observe`, `means`, `action`, `expect`, `hypothesis`, `success` | `text.*` | Same names. Numbers only as figure displays |
| `rule` (prose) | `conditions[]` and `parameters[]` | The app can render the rule from these, with the value's basis |
| `observations`, `labels` | `figures[]` with `source` | `observed` and `estimated` become the source kind |
| `valuePerDay`, `spendChangedPerDay`, `unit`, `impactTxt` | `impact` | Bounds point to figures; null when not computed |
| `confidence` `certain`, `strong` | `confidence.level` `high` | Set by code, with a basis |
| `confidence` `moderate` | `confidence.level` `medium` | |
| `confidence` `investigate` | `low`, or state `unknown` / `blocked` | Use a state when the system cannot judge |
| `prereqs`, `unlocks`, `gate` | `prerequisites[]` | `unlocks` can be derived from the dependency graph |
| `record` (pilot candidate) | `provenance.candidate_id` | Plus evidence excerpts and source count |
| `asOf` | `as_of` | Adds `conversions_settled` (rule 8) |
| `evidence` `{cols, rows}` | `data_table` | `rules` and `verdict` become conditions and figures |
| `verifyDays` | `verification.after_days` | |
| `minutes`, `effort` | `effort_minutes` | |
| `agent`, `fox`, `alsoFox`, `score`, `focus`, `ticket`, `cta`, `doneKey`, ... | not in the contract | App concerns, derived in the MVP |
| none | `account_id`, `state`, `reasons`, `review`, `safeguards`, `decision` | New. The app must show `state` and `reasons` and write `decision` |

## Rule mapping

"Candidate" means a research record in `knowledge-base/candidate-actions/`. A candidate turns into a playbook action only through the promotion gate. "Needs a candidate" means no record covers it yet. Under ADR 0001, extract one only when a slice plans it.

### Checks that run on real clients

| MVP check | Maps to | Change in behaviour |
|---|---|---|
| `pm.2.spend.spend_no_conversions` | `cand-verify-conversion-signal`, then `cand-hold-spend-pending-evidence` | Verify the signal before proposing a pause |
| `pm.2.spend.cpa_rising` | `cand-diagnose-acquisition-cost-increase`, after `cand-establish-verified-acquisition-cost` | The last 7 days are unsettled; must say so |
| `pm.2.spend.conversions_falling` | `cand-diagnose-acquisition-cost-increase` | Same settlement caveat; recent days undercount |
| `pm.2.spend.budget_shift` | `act-budget-pacing` (draft), `cand-PPDBldQMWc0-contextual-anomalies` | Judged against the intended schedule, not the past 28 days |
| `pm.2.spend.invalid_clicks_spike` | Needs a candidate | |
| `pm.2.audiences.segment_cpa_outlier` | `cand-separate-for-business-control`, partly | Scenario `device-review-restraint` advises caution |
| `pm.1.setup.search_budget_limited` | `cand-test-budget-increase` | Prerequisites: verified signal, approved limits, confirmed waste |
| `pm.1.setup.target_far_from_actual` | `cand-adjust-binding-bid-constraint`, `act-daily-budget-underspend` (draft) | Prerequisite: verified signal |
| `pm.1.setup.broad_without_smart_bidding` | `cand-review-match-type-and-bidding` | |
| `pm.1.setup.keyword_conflicts` | `cand-correct-unintended-negative` | |
| `pm.1.setup.not_serving` | `cand-diagnose-limited-delivery` | |
| `pm.2.creative_lp.creative_fatigue` | `cand-PPDBldQMWc0-asset-freshness` | |
| `pm.2.creative_lp.ad_strength_poor` | Needs a candidate | |
| `pm.2.creative_lp.creative_disapproved` | Needs a candidate | |

### Setup pilot (`engine/setup-actions.js`)

These already cite candidates by ID. Their thresholds (`SETUP_PILOT.signal`, `delivery`, `budget`, `rank`) move to house policy, and their priority constants move into the app's ranking.

| Pilot record | Candidate |
|---|---|
| `pilot-signal` | `cand-verify-conversion-signal` |
| `pilot-gap`, low impression share | `cand-diagnose-limited-delivery` |
| unintended negatives | `cand-correct-unintended-negative` |
| brand routing | `cand-restore-brand-routing` |
| budget test | `cand-test-budget-increase` |
| bid constraint | `cand-adjust-binding-bid-constraint` |
| wasteful coverage | `cand-quantify-confirmed-query-waste`, then `cand-tighten-wasteful-search-coverage` |

### Demo rules (`engine/rules.js`, synthetic clients)

| MVP rule | Maps to |
|---|---|
| `sw-` Spend-Watch | Same as `spend_no_conversions` |
| `ps-cut-`, `ps-inv-` (campaign costs 1.5x the search average) | `cand-establish-verified-acquisition-cost`, then `cand-diagnose-acquisition-cost-increase`. No cut before verification |
| `ps-realloc-` | Needs a candidate (scenario `budget-allocation` exists) |
| `ps-neg` (search terms with zero conversions) | `cand-quantify-confirmed-query-waste`. Waste is never inferred from zero conversions alone |
| `ps-brand` (brand CPC up, impression share high) | Needs a candidate (scenario `auction-insights` exists) |
| Secondary event set as primary | `cand-verify-conversion-signal` |
| Location "presence or interest", areas with no delivery | Needs a candidate |
| Landing page speed and conversion rate | Needs a candidate |
| Retargeting frequency (Meta) | Needs a candidate |
| Segment cost outliers, CPA up 25% | Same as the real-client checks above |
| Tracking completeness, volume and client-versus-server checks | Not playbook actions. They become engine data-quality checks that turn a recommendation into `unknown` |

The rubric gates in `engine/rubric.js` (`DF-1`, `GC-1` to `GC-4`) are prerequisites. They belong in `playbook/dependencies/`.

## Order of work

1. **This repo:** Slice 1, budget pacing end to end. The output is recommendation documents that pass `python -m delivery.validate --action`.
2. **MVP repo:** render the contract from the three example files in `delivery/schema/examples/`. Use a feature flag beside the existing cards.
3. **MVP repo:** write `decision` when the user approves, rejects or defers.
4. **Both:** retire each MVP rule once its playbook action is promoted and passes its evals. Until then, the MVP rule stays and is labelled as legacy.

## Handoff brief for a session in the MVP repo

Paste this into a new chat opened on the MVP repository:

> The Decision Intelligence System (repo `jacobgrowthfox/decision-intelligence-system`) now defines the format for recommendations: `delivery/schema/recommendation.schema.json`, explained in `docs/decisions/0003-recommendation-output-contract.md`, with examples in `delivery/schema/examples/`. Read `docs/mvp-integration.md` there for the field and rule mapping.
>
> Task:
> - Add a card renderer for that format next to the existing cards, behind a flag. Load the three example files as fixtures.
> - Show `state` and `reasons` for blocked, unknown and insufficient-data recommendations. Don't hide them.
> - Show the conditions with how each parameter was resolved, the prerequisites, the evidence excerpts with the independent source count, and a flag when `review.often_rejected` is true.
> - Print numbers only from `figures[].display`.
> - Write `decision` (approved, rejected or deferred, with an optional reason) when the user acts.
>
> Constraints:
> - Do not add or change detection rules or thresholds in the MVP. Do not compute impact or confidence in the UI.
> - Keep foxes, ranking and layout as they are.
> - Nothing is applied to ad accounts.

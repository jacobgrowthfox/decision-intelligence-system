# Decision Intelligence System: target architecture

Status: proposed. Today the repo contains only the research knowledge base (`knowledge-base/`). Everything else described here is to be built.

## Principle

An LLM must not read raw ads data and improvise. A specialist's work is split into three parts:

1. **Measure** (deterministic code): pacing, impression-share loss, CPA vs target, significance.
2. **Diagnose** (codified playbook): rules and dependency graphs derived from reviewed expert knowledge.
3. **Prioritize and explain** (LLM): choose what matters for this account's goals, connect findings, render Insight -> Action -> Impact.

The LLM never computes numbers. It calls tools that return verified values.

## Diagram

```mermaid
flowchart TD
  subgraph SRC[Sources]
    A1[Google Ads API<br/>metrics, change log]
    A2[Conversion data<br/>CRM, GA4, offline]
    A3[Business context<br/>margins, goals, LTV]
  end
  W[Warehouse and semantic layer<br/>raw, staging, marts at daily grain]
  A1 --> W
  A2 --> W
  A3 --> W

  subgraph DET[Deterministic logic]
    D[Diagnostics engine<br/>anomalies, waste, pacing]
    P[Playbook store<br/>rules and heuristics]
    O[Outcome memory<br/>changes and results]
  end
  W --> D
  W --> P
  W --> O

  L[LLM agent with tools<br/>queries data, weighs evidence, ranks actions]
  D --> L
  P --> L
  O --> L

  G[Guardrails<br/>validate, size impact]
  V[Delivery<br/>UI, API, apply]
  F[Feedback loop<br/>accept, reject, measure]
  L --> G
  L --> V
  L --> F

  subgraph OFFLINE[Offline authoring: knowledge-base/]
    K1[Transcripts] --> K2[Scenarios] --> K3[Principles] --> K4[Candidate actions]
  end
  K4 --> GATE{{Promotion gate<br/>review, typed triggers, tests}}
  GATE --> P
  F -. measured outcomes become evidence .-> K1
```

## Layers

| Layer | Responsibility | Repo folder | Status |
|---|---|---|---|
| Ingestion | Daily Google Ads API pulls (GAQL reports plus `change_event`), trailing re-pull window for backdated conversions, first-party conversion and business-context joins | `ingestion/` | to build |
| Warehouse and semantic layer | raw -> staging -> marts, as-of snapshots, one definition per metric (conversion, CPA, impression share lost) | `warehouse/` (dbt) | to build |
| Diagnostics engine | Detectors and decomposition (pacing, anomalies vs seasonal baseline, query waste), significance gates, sparse-data flags | `engine/` | to build |
| Playbook store | Executable, versioned action library compiled from reviewed candidates, plus dependency graphs | `playbook/` | to build (source material in `knowledge-base/`) |
| Outcome memory | Every recommendation, whether applied, measured result vs baseline | `feedback/` | to build |
| LLM agent | Tool-using agent that selects, connects and explains findings in a structured schema | `agent/` | to build |
| Guardrails | Every number traces to a tool result, every entity ID exists, impact sizing and risk caps, exclusions enforced | `agent/guardrails/` | to build |
| Delivery | Ranked recommendations via UI or API. Human approval first, apply only for low-risk classes later | `delivery/` | to build |
| Evals | Golden accounts, replay tests, numeric accuracy, ranking quality | `evals/` | to build |
| Research knowledge base | Transcripts, scenarios, principles, candidate actions with per-claim evidence | `knowledge-base/` | exists |

## Promotion gate

The gate converts a research candidate (`knowledge-base/candidate-actions/`) into an executable playbook action (`playbook/actions/`). It is the only path from research to runtime.

A candidate is promotable only when all of the following hold:

- Review decision is `accepted` with a named reviewer and date.
- Evidence meets the knowledge-base rules (for recurring principles, at least two independent sources).
- It has a machine-readable trigger (metric, comparison, parameterized threshold, scope, required data freshness).
- Thresholds are calibrated from account data, not taken from transcripts.
- Its `validation_plan` is implemented as tests in `evals/` and passes.
- Exclusions and safeguards are expressed as runtime checks.
- A separate implementation change links back to the candidate.

Sketch of the trigger block (proposal, to be validated against the first two slices):

```yaml
trigger:
  detector: budget_pacing
  inputs: [mtd_spend, monthly_budget, days_elapsed, days_in_month]
  condition: "mtd_spend / monthly_budget > (days_elapsed / days_in_month) + tolerance"
  parameters:
    tolerance: {source: account_calibrated, default: null}   # null means do not fire
  scope: campaign
  data_freshness_hours: 24
  on_missing_inputs: emit_unknown
```

## Build order

Build thin vertical slices, not layers.

1. Slice 1: budget pacing. Ingest, warehouse mart, detector, matcher, LLM rendering, guardrails, eval on a replayed pilot account.
2. Slice 2: search-term waste (confirmed query waste before tightening coverage, per the existing dependency graph).
3. Outcome memory and the feedback loop.
4. Further slices from the candidate backlog: conversion-signal verification, delivery diagnosis, budget tests.

## Known hard problems

- Conversions are backdated as attribution settles, so metrics are modeled as-of snapshots with a trailing re-pull window.
- Observational ads data is confounded. Prefer experiments and holdouts for high-stakes recommendations.
- Segment data can be thresholded or sparse, so detectors must know when not to fire.
- Tenant isolation: per-client OAuth, row-level security, and an audit log of every recommendation with inputs and model version.

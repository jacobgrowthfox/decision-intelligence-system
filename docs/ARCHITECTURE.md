# Decision Intelligence System: target architecture

Status: proposed. The repo contains the research knowledge base (`knowledge-base/`) and the playbook's contract (`playbook/schema/`, `playbook/validate.py`). Every runtime layer is still to be built. Significant decisions are recorded in `docs/decisions/`.

## Principle

An LLM must not read raw ads data and improvise. A specialist's work is split into three parts:

1. **Measure** (deterministic code): pacing, impression-share loss, CPA vs target, significance.
2. **Diagnose** (codified playbook): rules and dependency graphs derived from expert knowledge, with every recommendation judged by the end user.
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
    K1[Transcripts] --> K4[Candidate actions<br/>evidence inline]
    K1 -.-> K2[Scenarios and principles<br/>optional working notes]
  end
  K4 --> GATE{{Promotion gate<br/>typed triggers, evals, safeguards}}
  GATE --> P
  F -. accept and reject rates, calibration .-> P
```

## Layers

| Layer | Responsibility | Repo folder | Status |
|---|---|---|---|
| Ingestion | Daily Google Ads API pulls (GAQL reports plus `change_event`), trailing re-pull window for backdated conversions, first-party conversion and business-context joins | `ingestion/` | to build |
| Warehouse and semantic layer | raw -> staging -> marts, as-of snapshots, one definition per metric (conversion, CPA, impression share lost) | `warehouse/` (dbt) | to build |
| Diagnostics engine | Detectors and decomposition (pacing, anomalies vs seasonal baseline, query waste), significance gates, sparse-data flags | `engine/` | to build |
| Playbook store | Executable, versioned action library compiled from candidates, plus dependency graphs | `playbook/` | schema, validator and two draft examples built; no actions promoted |
| Outcome memory | Every recommendation, whether applied, measured result vs baseline | `feedback/` | to build |
| LLM agent | Tool-using agent that selects, connects and explains findings in a structured schema | `agent/` | to build |
| Guardrails | Every number traces to a tool result, every entity ID exists, impact sizing and risk caps, exclusions enforced | `agent/guardrails/` | to build |
| Delivery | Ranked recommendations via UI or API. Human approval first, apply only for low-risk classes later. Output contract: `delivery/schema/recommendation.schema.json` (ADR 0003); the GrowthFox MVP renders it ([mvp-integration.md](mvp-integration.md)) | `delivery/` | contract defined |
| Evals | Golden accounts, replay tests, numeric accuracy, ranking quality | `evals/` | to build |
| Research knowledge base | Transcripts, scenarios, principles, candidate actions with per-claim evidence | `knowledge-base/` | exists |

## Promotion gate

The gate converts a research candidate (`knowledge-base/candidate-actions/`) into an executable playbook action (`playbook/actions/`). It is the only path from research to runtime.

The gate (`playbook/promote.py`) is the only code that reads `knowledge-base/`; it runs by hand or in CI, never at runtime (ADR 0001). A candidate is promotable when all of the following hold:

- It carries per-claim evidence from its sources. Its source count is copied into the action and shown to users; two independent sources are not required.
- It has a machine-readable trigger that passes `playbook/validate.py` against `playbook/schema/action.schema.json`.
- Its parameters hold no numbers: each resolves through house policy, account calibration and client override, and an unresolved value emits `unknown` (ADR 0002).
- Its eval cases (normal, missing or stale, contradictory) exist in `evals/cases/` and pass.
- Exclusions and safeguards are expressed as runtime checks, including human approval and no automatic mutation.

There is no expert review step. The end user's approve or reject in the app is the review: the app shows each action's evidence and source count, and outcome memory flags actions that are often rejected (ADR 0001).

Worked examples of the action format: `playbook/schema/examples/budget-pacing.example.yaml` and `daily-budget-underspend.example.yaml`.

## Build order

Build thin vertical slices, not layers. Research extraction follows the slices: extract only what a planned slice needs (ADR 0001).

1. Slice 1: budget pacing. Ingest, warehouse mart, detector, matcher, LLM rendering, guardrails, eval on a replayed pilot account.
2. Slice 2: search-term waste (confirmed query waste before tightening coverage, per the existing dependency graph).
3. Outcome memory and the feedback loop.
4. Further slices from the candidate backlog: conversion-signal verification, delivery diagnosis, budget tests.

## Known hard problems

- Conversions are backdated as attribution settles, so metrics are modeled as-of snapshots with a trailing re-pull window.
- Observational ads data is confounded. Prefer experiments and holdouts for high-stakes recommendations.
- Segment data can be thresholded or sparse, so detectors must know when not to fire.
- Tenant isolation: per-client OAuth, row-level security, and an audit log of every recommendation with inputs and model version.

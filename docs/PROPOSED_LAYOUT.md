# Proposed repository layout

Existing content stays where it is. New folders are added beside `knowledge-base/`.

```
decision-intelligence-system/
├── CLAUDE.md                      # rules for Claude Code sessions
├── README.md                      # short overview, links to docs/
├── docs/
│   ├── ARCHITECTURE.md
│   └── decisions/                 # ADRs, one file per significant decision
├── knowledge-base/                # EXISTING: research only, never loaded at runtime
│   ├── sources/ scenarios/ principles/ candidate-actions/ schemas/ synthesis/
├── ingestion/
│   ├── google_ads/                # GAQL report definitions, API client, trailing re-pull
│   ├── conversions/               # CRM, GA4, offline imports
│   └── tests/
├── warehouse/                     # dbt project
│   ├── models/{staging,marts}/
│   ├── semantic/                  # metric definitions: conversion, CPA, impression share lost
│   └── tests/
├── engine/
│   ├── detectors/                 # pacing.py, query_waste.py, anomalies.py ...
│   ├── stats/                     # significance gates, sparse-data checks
│   ├── findings.py                # Finding schema: evidence, magnitude, confidence
│   └── tests/
├── playbook/                      # executable action library (compiled from reviewed candidates)
│   ├── schema/                    # JSON Schema for actions and dependency graphs
│   ├── actions/                   # one YAML per promoted action, with typed trigger
│   ├── dependencies/              # prerequisite graphs (from knowledge-base/*/dependencies.yaml)
│   ├── promote.py                 # the promotion gate
│   └── tests/
├── agent/
│   ├── tools/                     # semantic-layer SQL, detectors, playbook search, outcome lookup
│   ├── prompts/
│   ├── output_schema.py           # Insight -> Action -> Impact, evidence references
│   └── guardrails/                # number tracing, entity existence, impact caps
├── delivery/                      # API and UI for ranked recommendations
├── feedback/
│   ├── outcome_store/             # recommendations, applied or not, measured results
│   └── measurement/               # baseline and holdout comparison
├── evals/
│   ├── golden_accounts/           # replayable account snapshots plus expected findings
│   ├── cases/                     # derived from candidate validation_plan entries
│   └── run.py
└── infra/                         # orchestration (Dagster or Airflow), CI, secrets handling
```

## Moves and additions, in order

1. Add `docs/ARCHITECTURE.md` and `CLAUDE.md` (no code changes).
2. Create empty folders with a short README each stating purpose and status.
3. Add `playbook/schema/` and write the trigger schema against budget pacing.
4. Add `evals/golden_accounts/` with one anonymized replay of the pilot account.
5. Build Slice 1 (budget pacing) across `ingestion`, `warehouse`, `engine`, `playbook`, `agent`, `evals`.

Nothing moves out of `knowledge-base/`. The promotion gate reads from it and writes to `playbook/`.

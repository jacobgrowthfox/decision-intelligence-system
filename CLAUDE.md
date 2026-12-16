# CLAUDE.md

Project: Decision Intelligence System. It analyzes Google Ads account data and produces specialist-grade optimization recommendations. Read `docs/ARCHITECTURE.md` first.

## Architecture in one paragraph

Deterministic code measures and diagnoses. A reviewed, executable playbook says what to do. The LLM only selects, connects and explains findings. Research knowledge lives in `knowledge-base/` and reaches runtime only through the promotion gate (`playbook/promote.py`).

## Hard rules

1. Nothing in `knowledge-base/` is loaded by any runtime code. Never add a loader, sync job or import that reads that directory. Promotion goes through the gate only.
2. Candidate actions keep `production_eligible: false` inside `knowledge-base/`. Only the gate produces files in `playbook/actions/`.
3. Never invent thresholds, outcomes or timestamps. If a value is not supported by evidence or account data, leave it `null` and make the detector emit `unknown` instead of firing.
4. Every claim in knowledge-base records carries its own evidence entry. Preserve this through scenario -> principle -> candidate. Do not count templates as knowledge.
5. The LLM never computes numbers. Any number in a recommendation must come from a tool result and be traceable by the guardrails. Drop recommendations with unsupported numbers or nonexistent entity IDs.
6. No automatic mutations of Google Ads accounts (budgets, bids, targeting, tags, assets). Recommendations are proposals for human approval. Apply paths for low-risk classes need an ADR and explicit approval.
7. Diagnose before changing: respect the prerequisite graphs in `playbook/dependencies/` (for example verify the conversion signal before judging CPA).
8. Conversions are backdated. Model metrics as as-of snapshots and re-pull a trailing window. Never compare a settled period with an unsettled one without saying so.
9. Handle sparse data explicitly. Below the minimum-sample gate, report "insufficient data".

## Working conventions

- Build thin vertical slices (budget pacing, then search-term waste), not whole layers.
- Every new detector or playbook action ships with eval cases in `evals/cases/`, including a normal case, a missing or stale data case, and a contradictory case.
- Use ISO 8601 dates, stable IDs, repository-relative paths. Never reuse an ID.
- Record significant decisions as short ADRs in `docs/decisions/`. Read them before changing the gate, the playbook schema or the research workflow.
- Research extraction is slice-driven: add knowledge-base records only for a planned slice (ADR 0001).
- Secrets (Google Ads developer token, OAuth credentials, warehouse keys) come from the environment or a secret manager. Never commit them or place them in fixtures. Golden accounts are anonymized.
- Per-client isolation: queries are always scoped to one account ID. No cross-tenant reads.

## Commands

Fill in as the tooling lands.

- Tests: `pytest` (engine, playbook, agent)
- Warehouse: `dbt build --select <model>` from `warehouse/`
- Evals: `python evals/run.py`
- Validate playbook files: `python -m playbook.validate <file> ...`
- Validate house policy: `python -m playbook.policy` (`playbook/policy/house_policy.yaml`, ADR 0004)
- Validate recommendations: `python -m delivery.validate <file.json> ... [--action <action.yaml>]`
- Promotion gate check (not yet written): `python playbook/promote.py --check`

## Current status

`knowledge-base/` holds the research records. The layer folders (`ingestion/`, `warehouse/`, `engine/`, `playbook/`, `agent/`, `delivery/`, `feedback/`, `evals/`, `infra/`) are scaffolded with READMEs. `playbook/` has the action JSON Schema, a validator and tests; nothing is promoted yet. `delivery/` has the recommendation output contract the GrowthFox MVP will render (ADR 0003, `docs/mvp-integration.md`). Other folders have no code. Next milestone: Slice 1 (budget pacing) end to end.

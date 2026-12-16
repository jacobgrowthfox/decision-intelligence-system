# 0003. Recommendation output contract

- Status: accepted
- Date: 2026-12-16

## Context

The GrowthFox MVP, a separate app, shows recommendations it builds itself in `engine/rules.js` and related files. Its rules hard-code thresholds, compute impact in the browser and decide confidence in the same code that writes the prose. The target architecture gives each of those jobs to a different layer: code measures, the playbook decides, the LLM explains, and the end user approves (ADR 0001). The two systems need one shared format so the MVP can show what this system produces, and so the end user's decisions can flow back.

## Decision

1. **One JSON document per recommendation**, defined by `delivery/schema/recommendation.schema.json` and checked by `python -m delivery.validate`. It is the only interface between this system and the app.
2. **Four states, not just findings.** `fired`, `blocked` (a prerequisite is unsatisfied or unknown), `unknown` (missing or stale input, unresolved parameter) and `insufficient_data` (below the sample gate). Every state other than `fired` carries reasons and no impact estimate. The app shows these states; it does not hide them.
3. **Numbers live in figures.** Every number the user sees is a figure with a value, unit, display string and source. The prose may quote a figure's display but nothing else: the validator rejects any number in the text that no figure shows (number tracing, CLAUDE.md rule 5).
4. **The recommendation shows its reasoning.** It carries the action's conditions as evaluated, how each parameter was resolved (ADR 0002), the prerequisites from the dependency graph, the expert evidence with its independent source count, and the action's reject record (ADR 0001).
5. **Confidence and impact come from code.** The LLM writes `text`; it does not set `confidence`, `impact` or any figure.
6. **Safeguards are fixed.** `requires_approval` is always true and `auto_apply` always false (rule 6).
7. **Decisions are recorded on the recommendation.** The app writes `decision` (approved, rejected, deferred, with an optional reason). Outcome memory reads it for reject rates and calibration.
8. **Ranking, layout and the fox personas stay in the app.** The contract has no score, colour or persona fields.

## Consequences

- The MVP stops adding rule logic. Its rules are mapped to playbook actions or candidates in `docs/mvp-integration.md` and retire as the matching actions are promoted.
- `delivery/validate.py` also checks a recommendation against the action that produced it (`--action`). The guardrails layer will run both checks before anything reaches the app.
- Entity IDs cannot be checked by the schema; the guardrails check them against the account.

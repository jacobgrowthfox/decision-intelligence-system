# 0001. Promotion gate, review by end users, and a slimmer research chain

- Status: accepted
- Date: 2026-12-16

## Context

`docs/ARCHITECTURE.md` described a promotion gate that reads candidates from `knowledge-base/`, while hard rule 1 in `CLAUDE.md` says no code reads that directory. It also required an accepted expert review with a named reviewer, and two independent sources for recurring principles, before anything could be promoted.

In practice every research record is an unreviewed draft, most sources come from one organization, and the research supplies which checks to run and in what order, not their thresholds. Thresholds come from house policy, account calibration or client overrides (see ADR 0002).

## Decision

1. **The gate is the only code that reads `knowledge-base/`.** `playbook/promote.py` reads candidates and writes `playbook/actions/`. It runs by hand or in CI, never at runtime, and nothing imports it. The guard test in `playbook/tests/test_knowledge_base_isolation.py` allows that one file.
2. **The end user's decision is the review.** No expert review is required before promotion. Every recommendation is a proposal that the end user approves or rejects in the app. To make that judgement informed:
   - the app shows the evidence excerpts behind each action and how many independent sources support it;
   - outcome memory records accept and reject per action, and actions that are often rejected are flagged for a second look.
3. **Two independent sources are not required.** A single-source action can be promoted; its source count is shown to the user.
4. **The candidate is the unit that feeds the gate.** A candidate carries its own per-claim evidence. Scenarios and principles become optional working notes and synthesis; the gate does not depend on them. Existing records stay where they are.
5. **Research extraction is slice-driven.** No new scenarios or candidates are extracted until Slice 1 (budget pacing) runs end to end on a golden account. After that, extract only what a planned slice needs.
6. **Measured outcomes feed calibration and reject rates, not the transcript corpus.** The feedback loop updates account calibration and per-action accept and reject statistics in our own data.
7. **Dependency graphs stay first-class.** They move to `playbook/dependencies/` when the gate exists.

## Consequences

- The gate's checks are: a machine-readable trigger that passes `playbook/validate.py`, evidence present on the candidate, eval cases that exist and pass, and exclusions and safeguards expressed as runtime checks.
- Nothing stops a weak or misread source from reaching users except the evidence they see and the reject flagging, so the app must show provenance clearly.
- The knowledge-base review fields remain as an optional quality check on the research, no longer a gate.

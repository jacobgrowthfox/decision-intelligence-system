# evals/

**Status:** not yet implemented.
**Architecture layer:** Evals (see [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md#layers)).

Purpose: golden accounts, replay tests, numeric accuracy and ranking quality. Every detector or playbook action ships with cases here: a normal case, a missing or stale data case, and a contradictory case.

Planned contents (per [docs/PROPOSED_LAYOUT.md](../docs/PROPOSED_LAYOUT.md)):

- `golden_accounts/`: anonymized, replayable account snapshots plus expected findings
- `cases/`: derived from candidate `validation_plan` entries
- `run.py`: eval runner

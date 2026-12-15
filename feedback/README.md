# feedback/

**Status:** not yet implemented.
**Architecture layer:** Outcome memory and Feedback loop (see [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md#layers)).

Purpose: record every recommendation, whether it was accepted and applied, and its measured result against a baseline or holdout. Measured outcomes feed back to research as evidence.

Planned contents (per [docs/PROPOSED_LAYOUT.md](../docs/PROPOSED_LAYOUT.md)):

- `outcome_store/`: recommendations, applied or not, measured results
- `measurement/`: baseline and holdout comparison

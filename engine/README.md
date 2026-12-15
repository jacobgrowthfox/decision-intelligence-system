# engine/

**Status:** not yet implemented.
**Architecture layer:** Diagnostics engine (see [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md#layers)).

Purpose: deterministic detectors and decomposition (budget pacing, anomalies vs seasonal baseline, query waste), significance gates and sparse-data checks. Detectors emit `unknown` or "insufficient data" instead of firing when inputs are missing, stale or below the minimum sample.

Planned contents (per [docs/PROPOSED_LAYOUT.md](../docs/PROPOSED_LAYOUT.md)):

- `detectors/`: `pacing.py`, `query_waste.py`, `anomalies.py`, ...
- `stats/`: significance gates, sparse-data checks
- `findings.py`: Finding schema (evidence, magnitude, confidence)
- `tests/`

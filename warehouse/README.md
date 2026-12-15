# warehouse/

**Status:** not yet implemented.
**Architecture layer:** Warehouse and semantic layer (see [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md#layers)).

Purpose: a dbt project that turns raw ingested data into staging and mart models at daily grain, stored as as-of snapshots, with exactly one definition per metric (conversion, CPA, impression share lost).

Planned contents (per [docs/PROPOSED_LAYOUT.md](../docs/PROPOSED_LAYOUT.md)):

- `models/staging/`, `models/marts/`
- `semantic/`: metric definitions
- `tests/`

# playbook/

**Status:** not yet implemented.
**Architecture layer:** Playbook store, plus the promotion gate (see [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md#promotion-gate)).

Purpose: the executable, versioned action library and its prerequisite (dependency) graphs. Actions are compiled from reviewed candidates in `knowledge-base/candidate-actions/` and only the promotion gate writes to `actions/`. No other runtime code reads `knowledge-base/`.

Planned contents (per [docs/PROPOSED_LAYOUT.md](../docs/PROPOSED_LAYOUT.md)):

- `schema/`: JSON Schema for actions and dependency graphs
- `actions/`: one YAML per promoted action, with a typed trigger
- `dependencies/`: prerequisite graphs
- `promote.py`: the promotion gate
- `tests/`

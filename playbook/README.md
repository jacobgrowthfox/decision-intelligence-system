# playbook/

**Status:** partly implemented. The action schema and validator exist; no actions are promoted and the promotion gate is not written yet.
**Architecture layer:** Playbook store, plus the promotion gate (see [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md#promotion-gate)).

Purpose: the executable, versioned action library and its prerequisite (dependency) graphs. Actions are compiled from reviewed candidates in `knowledge-base/candidate-actions/` and only the promotion gate writes to `actions/`. No other runtime code reads `knowledge-base/`.

Planned contents (per [docs/PROPOSED_LAYOUT.md](../docs/PROPOSED_LAYOUT.md)):

- `schema/`: JSON Schema for actions and dependency graphs
- `actions/`: one YAML per promoted action, with a typed trigger
- `dependencies/`: prerequisite graphs
- `promote.py`: the promotion gate
- `tests/`

## What exists now

- `schema/action.schema.json`: JSON Schema (draft 2020-12) for one action: `category` (setup, spend, creative, audiences), `channel`, typed `trigger`, `exclusions`, `safeguards`, `provenance` and `eval_cases`.
- `schema/examples/budget-pacing.example.yaml`: worked example derived from the budget pacing candidate. A draft, not a promoted action.
- `validate.py`: schema check plus cross-field rules (condition expressions use only declared names and safe syntax, every input and parameter is used, provenance counts are consistent).
- `tests/`: validator tests and a guard that no code references `knowledge-base/` except the future `promote.py`.

Validate files with:

```bash
python -m playbook.validate playbook/schema/examples/budget-pacing.example.yaml
```

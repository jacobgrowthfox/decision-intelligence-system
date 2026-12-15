# agent/

**Status:** not yet implemented.
**Architecture layer:** LLM agent and Guardrails (see [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md#layers)).

Purpose: a tool-using agent that selects, connects and explains findings as Insight -> Action -> Impact. It never computes numbers; every number comes from a tool result. Guardrails drop any recommendation with an untraceable number or a nonexistent entity ID, and enforce impact caps and exclusions.

Planned contents (per [docs/PROPOSED_LAYOUT.md](../docs/PROPOSED_LAYOUT.md)):

- `tools/`: semantic-layer SQL, detectors, playbook search, outcome lookup
- `prompts/`
- `output_schema.py`: Insight -> Action -> Impact with evidence references
- `guardrails/`: number tracing, entity existence, impact caps

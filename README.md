# Decision Intelligence System

Analyzes Google Ads account data and produces specialist-grade optimization recommendations for human approval.

Deterministic code measures and diagnoses, a reviewed and executable playbook says what to do, and an LLM only selects, connects and explains findings. Research knowledge lives in `knowledge-base/` and reaches runtime only through the promotion gate.

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): target architecture, layers, promotion gate, build order
- [docs/PROPOSED_LAYOUT.md](docs/PROPOSED_LAYOUT.md): repository layout and migration steps
- [CLAUDE.md](CLAUDE.md): hard rules and conventions for working in this repo
- [knowledge-base/README.md](knowledge-base/README.md): research workflow and provenance rules

## Repository layout

| Folder | Layer | Status |
|---|---|---|
| [`knowledge-base/`](knowledge-base/) | Research knowledge base (offline, never loaded at runtime) | exists |
| [`ingestion/`](ingestion/) | Ingestion | not yet implemented |
| [`warehouse/`](warehouse/) | Warehouse and semantic layer | not yet implemented |
| [`engine/`](engine/) | Diagnostics engine | not yet implemented |
| [`playbook/`](playbook/) | Playbook store and promotion gate | not yet implemented |
| [`agent/`](agent/) | LLM agent and guardrails | not yet implemented |
| [`delivery/`](delivery/) | Delivery | not yet implemented |
| [`feedback/`](feedback/) | Outcome memory and feedback loop | not yet implemented |
| [`evals/`](evals/) | Evals | not yet implemented |
| [`infra/`](infra/) | Orchestration, CI, secrets handling | not yet implemented |

## Tests

```bash
pip install -e ".[test]"
pytest
```

No tests exist yet, so `pytest` currently reports "no tests ran".

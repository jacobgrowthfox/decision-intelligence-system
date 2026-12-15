# infra/

**Status:** not yet implemented.
**Architecture layer:** cross-cutting; runs and connects all layers (see [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md)).

Purpose: orchestration (Dagster or Airflow, not yet decided), CI, and secrets handling. Secrets come from the environment or a secret manager and are never committed.

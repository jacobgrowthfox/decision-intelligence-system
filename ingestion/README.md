# ingestion/

**Status:** not yet implemented.
**Architecture layer:** Ingestion (see [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md#layers)).

Purpose: daily Google Ads API pulls (GAQL reports plus `change_event`), a trailing re-pull window so backdated conversions settle, and joins with first-party conversion data and business context (margins, goals, LTV). Output lands in the raw layer of `warehouse/`.

Planned contents (per [docs/PROPOSED_LAYOUT.md](../docs/PROPOSED_LAYOUT.md)):

- `google_ads/`: GAQL report definitions, API client, trailing re-pull
- `conversions/`: CRM, GA4 and offline conversion imports
- `tests/`

Credentials come from the environment or a secret manager, never from this repo. Every pull is scoped to one account ID.

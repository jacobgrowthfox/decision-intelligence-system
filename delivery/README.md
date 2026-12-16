# delivery/

**Status:** output contract defined; no API or UI yet.
**Architecture layer:** Delivery (see [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md#layers)).

Purpose: hand ranked recommendations to the app for human approval. No automatic changes are made to Google Ads accounts. An apply path for low-risk classes first needs an ADR in `docs/decisions/` and explicit approval.

## Recommendation contract

`schema/recommendation.schema.json` defines one recommendation: one playbook action evaluated against one target in one account. The rationale is in [ADR 0003](../docs/decisions/0003-recommendation-output-contract.md). For how the GrowthFox MVP adopts it, see [docs/mvp-integration.md](../docs/mvp-integration.md).

Validate a recommendation:

```bash
python -m delivery.validate FILE.json [FILE.json ...] [--action playbook/actions/ACTION.yaml]
```

Besides the schema, the validator checks:

- **Number tracing.** Every number in the prose, reasons and bases must appear in a figure's `display`. The only exceptions are `verification.after_days` and `effort_minutes`.
- **States.**
  - `fired` needs a true condition, satisfied prerequisites and a confidence.
  - Every other state needs reasons whose codes fit the state, and no impact estimate.
  - `blocked` needs an open prerequisite.
- **Figures.**
  - A condition decided true or false cannot rely on an unknown figure.
  - A null value never prints as a number.
- **Settlement.** A window whose conversions are not yet settled needs a `settlement_note`.
- **Provenance and review.** Evidence sources must be listed, and rejections cannot exceed showings.
- **Action match.** With `--action`, the recommendation is checked against its playbook action: id, version, category, platform, output kind, conditions and their expressions, parameter names and candidate.

The examples in `schema/examples/` show three states: fired, unknown and blocked. Their numbers come from a made-up account. They are illustrations, not policy values.

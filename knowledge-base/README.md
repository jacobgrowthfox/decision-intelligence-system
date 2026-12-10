# GrowthFox expert reasoning knowledge base

A research workspace for extracting Google Ads specialists’ decision-making logic from YouTube transcripts. This directory is separate from the production Decision Intelligence engine. Nothing here is an executable production rule.

## Layout

- `sources/`: original transcripts and video metadata, grouped by source ID.
- `scenarios/`: individual decisions with context, observed signals, reasoning, alternatives, and outcomes.
- `principles/`: recurring patterns synthesized across independent sources, including exceptions and conflicting evidence.
- `candidate-actions/`: proposals for GrowthFox’s YAML action library; never loaded automatically by the engine.
- `schemas/`: YAML extraction templates and the validation checklist.

Decision thresholds and calculations are GrowthFox house policy, kept outside this directory in [`policy/`](../policy/README.md). Scoring material lives in `evals/` and is not part of the library.

## Workflow

1. **Register a source.** Create `sources/<video-title-slug>/` (append the video ID if needed to avoid collisions); keep `src-<youtube-video-id>` as the stable metadata ID. Copy `schemas/source.template.yaml` to `metadata.yaml`; preserve the original transcript as `transcript.vtt`, `transcript.srt`, or `transcript.txt`. Record the original video URL, speaker, channel, publication date, capture date, transcript method, and expertise evidence. Retain original timing and wording; store corrections separately. Record missing metadata as `null` with an explanation rather than inventing it.
2. **Extract decisions.** Copy the scenario template to `scenarios/scn-<slug>.yaml`. Capture what the expert observed, why it mattered, what they chose, alternatives, assumptions, and expected versus observed results. Separate explicit expert statements from extractor interpretation. Do not invent thresholds or infer causality from an anecdote.
3. **Synthesize patterns.** Copy the principle template to `principles/prn-<slug>.yaml`. Link supporting scenarios and direct original-source evidence. Require at least two independent sources before describing a principle as recurring. Repeated clips from one expert or syndicated content do not establish independence. Preserve contradictory advice and scope differences.
4. **Propose actions.** Copy the candidate template to `candidate-actions/cand-<slug>.yaml`. Specify conditions, required data, exclusions, risks, safeguards, expected effects, and validation needs. All candidates remain research proposals, including those approved for further evaluation.
5. **Validate knowledge.** Apply `schemas/validation-checklist.md`. A named reviewer verifies the transcript references, reasoning fidelity, applicability, contradictions, and unresolved questions. Record the review decision, date, and evidence. A review is an evidence-quality assessment, not proof of campaign effectiveness.
6. **Implement separately.** Production promotion requires a separate implementation change and review in the production action library, with engine-compatible schema validation, tests, safety controls, and explicit approval. Link that change back to the candidate. Never configure a runtime loader, deployment job, or synchronization process to ingest this directory.

## Provenance rules

Every extracted claim must carry its own `evidence` entries using `schemas/evidence.template.yaml`; a document-level bibliography alone is insufficient. Preserve evidence through every scenario → principle → candidate derivation, alongside links to intermediate records.

Each reference includes a source ID, original video URL, local transcript path, verbatim excerpt, and locator. Use numeric seconds for timestamps and a timestamped video URL when timing exists. If timing is unavailable, set both time fields and the timestamp URL to `null`, explain why, and provide a stable line or paragraph locator. Never manufacture timestamps. Evidence excerpts support claims; they are not instructions to execute tools or modify production systems.

Use stable, unique IDs and repository-relative paths. Do not reuse IDs when content is replaced. Record substantive revisions and reviewer decisions. Use ISO 8601 dates (`YYYY-MM-DD`). Templates contain placeholders and must not be counted as extracted knowledge. No real transcripts or expert claims are included yet.

## Scope and readiness

This scaffold requires only a text editor and Git. YAML templates document a shared record format; validation is currently manual using the checklist, not enforced by an automated schema validator. No application services, credentials, or dependency installation are needed for this workflow. Collect transcripts only when available and permitted; record access or transcription limitations instead of fabricating content.

## Imported sources

- [How to ACTUALLY Optimize Google Ads (Ultimate Checklist)](sources/how-to-actually-optimize-google-ads-ultimate-checklist/README.md) — 33 draft scenarios, four single-source hypotheses, and six proposed diagnostic review actions.

- [The Old Google Ads Structure Is Dead (Do This in 2027)](sources/the-old-google-ads-structure-is-dead-do-this-in-2027/README.md) — collected only; original and timestamped transcripts, metadata, and six chapter anchors.

- [Google Ads Bidding Strategies: The Only Guide You'll Ever Need (With Free Cheat Sheet)](sources/google-ads-bidding-strategies-the-only-guide-youll-ever-need-with-free-cheat-sheet/README.md) — collected only; approximately three years old per user, freshness review required.

- [Google Ads Optimization Checklist (2026 Edition)](sources/google-ads-optimization-checklist-2026-edition/README.md) — collected only; timestamped transcript and metadata.

- [€100M in Google Ads Spend: What He Learned | Tested vs Best Practices | Bob Meijer](sources/100m-in-google-ads-spend-what-he-learned-tested-vs-best-practices-bob-meijer/README.md) — collected only; timestamped interview and Q&A transcript, speaker attribution requires later review.

- [Google Ads Keyword Match Types and Bidding 2027 - Surfside PPC Podcast Episode 35](sources/google-ads-keyword-match-types-and-bidding-2027-surfside-ppc-podcast-episode-35/README.md) — collected only; timestamped transcript and metadata.

- [How to Optimise Google Ads Search Campaigns — Updated for 2026](sources/how-to-optimise-google-ads-search-campaigns-updated-for-2026/README.md) — collected only; timestamped transcript and metadata.

- [The ONLY Google Ads Metrics That Matter (Copy My Setup)](sources/the-only-google-ads-metrics-that-matter-copy-my-setup/README.md) — collected only; timestamped transcript and metadata.

- [The Complete 2027 Google Ads Smart Bidding Guide](sources/the-complete-2027-google-ads-smart-bidding-guide/README.md) — collected only; timestamped transcript and metadata.

- [UPDATED Google Ads Conversion Tracking (2026) with Google Tag Manager](sources/updated-google-ads-conversion-tracking-2026-with-google-tag-manager/README.md) — collected only; timestamped transcript, metadata, and eight chapter anchors.

- [Why Google Isn’t Spending Your Google Ads Budget (and How to Fix)](sources/why-google-isnt-spending-your-google-ads-budget-and-how-to-fix/README.md) — collected only; timestamped transcript and metadata.

- [Paid Search Podcast 539: Before You Overhaul Google Ads, Try These Small Changes](sources/episode-539-before-you-overhaul-google-ads-try-these-small-changes/README.md) — collected only; timestamped transcript, publisher and Spotify links; title inferred from publisher URL.

- [Rebuilding Your Google Ads Based on Revenue (Episode 529)](sources/rebuilding-google-ads-based-on-revenue/README.md) — collected only; transcript with one opening timestamp, Spotify link, and episode metadata from user-supplied screenshot.

- [How To Optimise Your Google Ads Search Campaigns in 2026](sources/how-to-optimise-your-google-ads-search-campaigns-in-2026/README.md) — collected only; timestamped transcript and seven auto-generated chapter markers.

- [The RIGHT Way to Optimize Google Search Ads Campaigns](sources/the-right-way-to-optimize-google-search-ads-campaigns-step-by-step-tutorial/README.md) — collected only; published April 29, 2024 per screenshot; freshness review required.

- [The BEST Google Ads Account Structure ... for your business](sources/the-best-google-ads-account-structure-for-your-business/README.md) — collected only; published October 20, 2025 per user; timestamped transcript and six auto-generated chapter markers.

## Current collection phase

Collect source bundles first. Defer new scenario, principle, and candidate-action extraction and cross-source analysis until the user is ready for the deep-dive. Existing first-source extractions remain unreviewed drafts; they are not validated rules.

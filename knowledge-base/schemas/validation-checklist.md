# Knowledge validation checklist

Apply to each completed record. Templates are not valid extracted records until placeholders are replaced and required lists are populated. Record the reviewer, date, decision, and rationale in the record. Use `needs_revision` if evidence is missing; do not mark unsupported claims accepted.

- [ ] IDs are unique, referenced records exist, and repository-relative transcript paths resolve.
- [ ] Source metadata identifies the original video and speaker; missing information and transcription limitations are explicit.
- [ ] Every claim (including exceptions, conflicts, and synthesized recommendations) has direct original-source evidence, not only an intermediate record link.
- [ ] Excerpts match the original transcript and support the claim in context. Interpretation is labeled separately from explicit expert statements.
- [ ] When available, start/end seconds are nonnegative, end is at least start, and the timestamp URL points to the same video and start time.
- [ ] When timing is unavailable, both time fields and timestamp URL are null, with a reason and a stable transcript locator.
- [ ] Context, measurement windows, attribution limits, assumptions, and unknowns are retained. Expert thresholds and measured outcomes are not invented. Decision thresholds are not written into records: they are referenced by key from GrowthFox house policy (`policy/`), which is versioned and tested separately.
- [ ] Recurring principles have at least two independent sources, an independence rationale, linked scenarios, and documented conflicting evidence or a note that none was found in the reviewed material.
- [ ] Candidate actions with branches name the `policy_refs` that decide them. Words like "enough", "material" or "inconclusive" point to a policy check.
- [ ] Candidate actions specify required inputs, preconditions, exclusions, risks, safeguards, and a concrete validation plan. Unsupported details remain unresolved questions.
- [ ] `production_eligible` remains false. No runtime import or automatic promotion is introduced. Any implementation is a separate approved and tested production change.
- [ ] Review decisions distinguish evidence fidelity from demonstrated campaign effectiveness; revision notes preserve substantive changes.

This checklist is a manual validation contract. The `.template.yaml` files are extraction templates, not executable JSON Schema or engine action definitions.

# Spend & optimization pilot

These six research candidates support the manual Hue Therapy relaunch review. They use the existing action format and remain proposals for human review.

- [Establish a reliable cost per qualified enquiry](cand-establish-verified-acquisition-cost.yaml)
- [Identify spend on searches the business does not want](cand-quantify-confirmed-query-waste.yaml)
- [Find what drove up the cost of acquiring enquiries](cand-diagnose-acquisition-cost-increase.yaml)
- [Set a relaunch budget and decide when to review it](cand-set-relaunch-spend-guardrails.yaml)
- [Hold spend until there is enough comparable evidence](cand-hold-spend-pending-evidence.yaml)
- [Review what a budget increase bought before keeping it](cand-review-incremental-budget-impact.yaml)

The [dependency graph extension](dependencies.yaml) reuses the Setup actions for conversion verification, negative-keyword changes, and budget increase tests. Evaluate the two graph files together.

## Hue Therapy walkthrough

Use September 1, 2024 through April 30, 2025 inclusive in the account time zone. Hue Therapy is in Establish Baseline. The reusable records take those details as inputs.

| Decision | Evidence and expected branch |
| --- | --- |
| Can Hue use historical cost per enquiry? | Sep–Oct 2024 shows 140 recorded conversions from 236 clicks. Verify the signal and reconcile attributable qualified enquiries before accepting a baseline. Use a fresh relaunch baseline if the historical periods cannot be reconciled. |
| Can Hue identify unwanted spend before tracking is verified? | Yes, if historical search terms and costs are available and Hue confirms the actual intent. If terms for this window are unavailable, request them and leave exposure unknown. November 2026 pilot queries are outside this review. |
| Did acquisition cost get worse? | Compare matched periods after verifying outcome definitions and lag. If one period remains doubtful, the next action is to establish a comparable baseline. |
| How much should Hue commit at relaunch? | Confirm an affordable test cap and an acceptable cost per qualified enquiry. Plan the review even if tracking verification is pending. Apply the existing budget-test action only after verified economics and authorised headroom support an increase. |

For the round-two walkthrough, a hold can proceed while verification is pending. Review an implemented increase after verification lag against a comparable baseline and an agreed ceiling for incremental qualified enquiry cost.

Cross-campaign reallocation awaits evidence of a credible alternative use of budget.

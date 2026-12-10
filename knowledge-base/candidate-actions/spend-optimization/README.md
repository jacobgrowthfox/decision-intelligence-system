# Spend & optimization pilot

These six research candidates cover spend decisions for any client. They use the existing action format and remain proposals for human review.

- [Establish a reliable cost per qualified enquiry](cand-establish-verified-acquisition-cost.yaml)
- [Identify spend on searches the business does not want](cand-quantify-confirmed-query-waste.yaml)
- [Find what drove up the cost of acquiring enquiries](cand-diagnose-acquisition-cost-increase.yaml)
- [Set a relaunch budget and decide when to review it](cand-set-relaunch-spend-guardrails.yaml)
- [Hold spend until there is enough comparable evidence](cand-hold-spend-pending-evidence.yaml)
- [Review what a budget increase bought before keeping it](cand-review-incremental-budget-impact.yaml)

The [dependency graph extension](dependencies.yaml) reuses the Setup actions for conversion verification, negative-keyword changes, and budget increase tests. Evaluate the two graph files together.

## Using these actions

Every action here uses the house-policy checks in [`policy/`](../../../policy/README.md) to decide which branch applies:

- `rate_check` and `cost_decomposition` for whether a change is real;
- `incremental` whenever two spend levels are compared;
- `zero_outcome_stop` for stop decisions;
- `review_point` for when a hold ends;
- `default_spend` when no budget is supplied.

Answers follow the policy answer contract: direction, spend level, volume effect, what would change the decision, and an exit for every hold.

Client facts (stage, economics, verification) come from the client profile in `policy/clients/`, never from this folder.

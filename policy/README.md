# GrowthFox house policy (pilot)

This folder holds GrowthFox's own decision rules: thresholds, calculations and the answer
contract Paid Fox must follow. It sits **alongside** the knowledge base, not inside it:

| Layer | Folder | What it holds | Needs |
|---|---|---|---|
| Evidence | `knowledge-base/` | What specialists said, with transcript provenance | Citations, review |
| House policy | `policy/` | GrowthFox's rules: when evidence is enough, when to stop, how far to move spend | An owner, a version, tests |

The knowledge base still forbids putting invented thresholds in an expert's mouth. That rule is
unchanged. House policy is not an expert claim, so it doesn't need a transcript citation. It is
versioned and tested instead.

## Files

- `thresholds.yaml`: house defaults. Every money figure is relative to the client's own ceiling, floor or spend, so one file serves every business.
- `presets.yaml`: adjustments for kinds of business (lead gen, ecommerce, low volume, lifecycle stage). These are picked automatically from the client profile, never by client name.
- `clients/<id>/profile.yaml`: business facts only (outcome definition, economics, verification, lag, computed volume). No rules.
- `checks.py`: the calculations. Standard library only; uses PyYAML if it is installed, otherwise the built-in `miniyaml.py` reader.
- `miniyaml.py`: a small YAML reader for environments without PyYAML.
- `run.py`: runs checks for one decision and prints the lines Paid Fox must quote.
- `tests/`: unit tests. Run them with `python -m unittest discover policy/tests`.

Precedence: house default → presets (in order) → client `overrides`.

## How Paid Fox uses it

1. Identify the client and the decision. Write the decision's inputs to a case file (see `run.py` for the format). Case-specific facts, such as an agreed ceiling or verification that now exists, go in the case file's `economics` or `outcome` keys. Keep case files outside this repository.
2. Run `python policy/run.py case.yaml`.
3. Write Insight → Action → Impact. Quote the check lines and act on them:

| Check | Use it when | What the answer must do with it |
|---|---|---|
| `rate_check` | Any "did X get better or worse" on counts (bookings per click, orders per day) | Use the label wording exactly: *clearly better/worse*, *leans better/worse*, or *consistent with normal variation*. "Leans" means say the direction; don't just say "too early". |
| `cost_decomposition` | Cost per outcome changed | Name which part moved (click price or outcomes per click) and how certain each is. |
| `zero_outcome_stop` | Someone wants to stop for lack of results | Give the stop point (spend and day), counting only spend past the outcome lag. Don't stop before it unless tracking is broken. |
| `incremental` | **Any** comparison of two spend levels, planned or past | Judge on the marginal figure, never the blended average. There are three outcomes: over the target → return to the lower level; within it with a real uplift → keep; within it but not yet clear → keep testing the higher level and review (don't revert). State the volume effect. |
| `segment_check` | One keyword, audience, device or other segment looks better or worse | Compare it with the rest of the campaign, never with another small segment. Use the adjusted label (it allows for picking the best or worst of N), and give the size of the lever. A "tiny reach" flag means more budget won't scale it. |
| `volume_change` | Any proposed cut or increase, including one the business has mandated | Give the estimated change in outcomes per 28 days, labelled as an estimate. |
| `review_point` | Recommending a hold or waiting for data | Review at the operating checkpoint (at most 28 days by default), not at a distant statistical sample. If the change isn't clear by then, treat it as no material change and decide on the economics. |
| `default_spend` | No budget was supplied | Propose the figure as a proposal subject to approval, with the next step size. |

## Answer contract

Every Spend & optimization answer must contain:

- **direction**: better / worse / flat / unclear, using the check label.
- **spend_level**: a figure, or "no change"; a proposal if none was supplied.
- **volume_effect**: what happens to the number of outcomes, even when the answer is to cut.
- **decision_changes_if**: the specific fact or number that would flip the recommendation.
- For any **hold**: the exit metric and value, the expected date, and the action if it is met or not met.

## Proxy outcomes

If a lead-gen client can't verify outcomes, decisions use the proxy (for example Start Booking), labelled as a proxy, within the approved cap, with a date to set up verification. Performance-based increases still wait for verified outcomes. A missing verification step never blocks a decision forever.

## Changing the policy

Change `thresholds.yaml` or `presets.yaml` in a reviewed commit, bump `version`, and run the tests. Before release, rerun the scenario regression set (kept outside this repository) across more than one kind of business.

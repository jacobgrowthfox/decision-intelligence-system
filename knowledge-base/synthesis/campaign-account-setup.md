# Campaign & account setup

This synthesis draws on the [collected sources](../sources/publication-dates.md) and focuses on decisions that change account configuration or diagnose a configuration constraint. The [first ten action records](../candidate-actions/campaign-account-setup/) are proposals for the scenario walkthrough.

| Decision | What changes the recommendation | Source evidence |
| --- | --- | --- |
| Can we rely on the conversion signal? | Test that a real outcome reaches the campaign goal. A reliable submission event may still be a poor proxy for a qualified lead. Verify the signal before judging changes based on it. | [Tracking walkthrough at 8:43](https://www.youtube.com/watch?v=YNvOZVP3xcE&t=523s), [Revenue-based bidding episode](https://www.buzzsprout.com/57538/episodes/19749924-rebuilding-your-google-ads-based-on-revenue) |
| What is limiting delivery? | Start with eligibility and intended delivery. Search impression-share loss can help distinguish budget from rank. Check demand, settings, and recent changes before assigning a cause. | [Underspend diagnosis at 3:25](https://www.youtube.com/watch?v=57dmkmi9vmE&t=205s), [Change history at 9:27](https://www.youtube.com/watch?v=RCRPj2JmqCY&t=567s) |
| Is the query coverage too wide or too narrow? | An unintended exclusion and proven irrelevant spend call for different changes. Broad match calls for a review of actual terms, conversion signals, and controls. A deliberately routed or excluded term can be working as intended. | [Match types at 8:19](https://www.youtube.com/watch?v=hvEjXZWAUUo&t=499s), [Search optimization at 8:02](https://www.youtube.com/watch?v=SZKyWw7KkRQ&t=482s), [Paid Search Podcast 539](https://www.chrisschaeffer.com/episodes/episode-539-before-you-overhaul-google-ads-try-these-small-changes) |
| Would a bid or budget change help? | Test a bid adjustment when evidence points to a binding constraint and the business can tolerate it. Test more budget when qualified economics and headroom support it. If query waste explains the pressure, address it first. Guides use different volume and stability heuristics, so no expert threshold is adopted as fact here. Numerical gates are GrowthFox house policy in `policy/thresholds.yaml`. | [Smart Bidding at 13:30](https://www.youtube.com/watch?v=429LxL3IpWM&t=810s), [Older bidding guide](https://www.youtube.com/watch?v=IKLR3z0dtgs), [Budget review at 16:32](https://www.youtube.com/watch?v=ngNw8xJ8Rq8&t=992s), [Paid Search Podcast 539](https://www.chrisschaeffer.com/episodes/episode-539-before-you-overhaul-google-ads-try-these-small-changes) |
| Combine campaigns or give a segment its own controls? | Consolidate when goals and controls are compatible and fragmentation matters. Split when a business requirement warrants independent control. Keep brand routing intentional and check whether extra complexity is justified by outcomes. | [Account structure at 2:16](https://www.youtube.com/watch?v=hYEujorNIsk&t=136s), [Ultimate Checklist](https://www.youtube.com/watch?v=PPDBldQMWc0), [Bob Meijer at 36:42](https://www.youtube.com/watch?v=fk7X_A7b1VM&t=2202s), [Brand routing at 4:58](https://www.youtube.com/watch?v=ngNw8xJ8Rq8&t=298s) |

## Scenario walkthrough

Render each result as **Insight → Action → Impact**. A diagnostic action is appropriate when a missing fact changes the intervention. Use a numerical impact only when inputs and assumptions support it. Historical spend on flagged queries measures exposure and cannot establish cash savings by itself.

Start with these conditional relationships. Measurement verification can unblock performance-based bidding and budget decisions. Delivery diagnosis can identify a binding bid constraint or a routing issue. Confirmed waste can take priority over increasing spend. Eligibility diagnosis can proceed while measurement is under investigation. Use the walkthrough to verify which relationships belong in the graph.

The first batch emphasizes Search delivery, measurement, configuration, and structure. Offering coverage, location or network changes, and Shopping-specific configuration can be evaluated against the incoming scenarios.

## Rendering the recommendation

- **Insight** names the observation and the most decision-relevant evidence. Explain what it suggests and mark unverified causes or missing report fields.
- **Action** names the entity and a specific next step. If a missing fact changes the intervention, state the check and the supported branch. Describe the setting and scope for a proposed change.
- **Impact** follows the selected action. Use “To look into” when the current step is to verify evidence. Use “Room to grow” when evidence supports a growth test. Keep recorded spend or conversion counts distinct from projected savings or incremental enquiries.
- Carry account-wide data limitations into any scenario that relies on them. Take the client's lifecycle stage from its profile in `policy/clients/`. Use specific prerequisites to decide whether individual actions can proceed.

See the [pilot dependency graph](../candidate-actions/campaign-account-setup/dependencies.yaml).

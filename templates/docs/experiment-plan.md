# Experiment plan

**These are proposals. No experiment has been carried out.** Sample sizes use rates from Olist's history. The simulations check the size of a test, not whether an idea works.

All sizes: two-sided test at 5%, power 80%, two equal groups.

## Experiment A: ask for the review after the parcel arrives

| Item | Plan |
|---|---|
| Hypothesis | Customers who are asked before arrival rate the wait. Asking afterwards gives fewer low ratings |
| Null / alternative | The share of 1 and 2 star reviews is the same / differs |
| Unit | Order, assigned by a hash of the order ID on the planned survey day |
| Eligible | Orders not delivered on the day the survey would go out. Others are not affected |
| Control | Survey on the usual day |
| Treatment | Survey the day after confirmed delivery, or after 30 days if nothing arrives |
| Primary measure | Share of 1 and 2 stars. It was [[xa_base]] for such orders |
| Secondary | Average stars, share that answers, words about delivery |
| Guardrails | The share that answers must not fall by more than 3 points. Support contacts must not rise |
| Smallest effect worth finding | [[xa_effect]] points |
| Size | [[xa_n]] reviews per group |
| Length | About [[xa_months]] months at the recent volume of [[xa_month_n]] such reviews a month |

| Smallest effect | Reviews per group | Months at average volume | Months at April to July 2018 volume |
|---|---|---|---|
[[xa_table]]

In 4,000 simulated tests of this size the effect was found [[xa_power]] of the time. With no effect, [[xa_false]] gave a false alarm.

**Possible bias:** customers in the treated group answer later and may have calmed down. That is part of the effect, so report it. Not everyone answers, so compare all assigned orders too.

## Experiment B: model-based delivery dates

| Item | Plan |
|---|---|
| Hypothesis | The checkout-safe model lowers the late rate without a harmful loss of sales |
| Null / alternative | The late rate is the same / differs |
| Unit | Customer, so nobody sees two kinds of dates |
| Eligible | All customers, except orders with a manual extension |
| Control | Today's date |
| Treatment | Date from the model |
| Primary measure | Late rate |
| Secondary | Days promised, over 7 days late, low reviews, repeat purchase after 180 days |
| **Guardrail** | **Conversion must not fall by more than 5% of its level** |
| Smallest effect worth finding | 1.5 points |
| Size | [[xb_n]] orders per group |
| Length | About [[xb_weeks]] weeks at [[xb_week_n]] orders a week, plus 45 days until all orders have arrived |

| Smallest effect | Orders per group | Weeks |
|---|---|---|
[[xb_table]]

**The guardrail decides the length.** Olist's conversion rate is not in the data, so these are examples:

| Assumed conversion | Largest accepted fall | Visitors per group |
|---|---|---|
[[xb_conv]]

If there is not enough traffic for that, say so before the start and accept a larger limit. Do not leave the guardrail out.

**Possible bias:** both groups share the same carriers, so a large rollout could behave differently. Orders have to be complete before counting, or slow ones are missing, the same error as August in this data.

## Rules for both

- **Group sizes:** check every day with a chi-squared test. If p is below 0.001, stop and find the fault before reading results.
- **No early winner.** Look once, at the planned size. Stop early only for harm: a guardrail broken at 99% certainty, checked weekly.
- **Roll out** if the primary measure improves, every guardrail holds and no large state gets worse.
- **Write down** the plan before the start, and report the result either way.

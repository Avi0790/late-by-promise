# Methodology

## How every rule is scored

For each month from September 2017 to July 2018, dates are set using only what was known on its first day, and then compared with the real arrival. The model learns again each month from orders at least 45 days old. Orders still under way enter at their present age.

| Period | Orders | Weeks | Note |
|---|---|---|---|
| All | [[all.orders]] | [[all.weeks]] | The main view |
| Early: before 15 January 2018 | [[early.orders]] | [[early.weeks]] | Settings were chosen here |
| Middle: 15 January to 28 February 2018 | [[middle.orders]] | [[middle.weeks]] | Used for no setting. The slowest weeks |
| Final: March to July 2018 | [[final.orders]] | [[final.weeks]] | After the freeze on 1 March 2018 |

**This is retrospective.** I had seen these months in earlier versions, and the extend-only rule came after that. The word "test" in this project means "scored on orders the rule had not learned from". It does not mean an untouched validation set.

## The rules

| Rule | Role | Effort | Assumed cost, build / month (BRL) | Known at checkout |
|---|---|---|---|---|
[[register_table]]

**Target:** at most [[target]] late. It is Olist's own late rate on outcomes known at the freeze, rounded.

**Added days:** 1, 2, 3 and 5 were fixed before scoring. The pilot number is the fewest that reach the target. At the freeze the rule chose [[frozen_days]], which then had [[p2.final.late]] late from March to July and [[p2.all.late]] over all months. With all months known it chooses [[pilot_days]]. If no tried number reaches the target, the rule returns "no eligible number" and the build stops. It does not fall back to the largest.

**Days by state:** each month, the days each state would have needed in the last half year. Never negative.

**Model, only to extend:** the date is the later of Olist's and the model's, at most [[cap]] days later. The cap had the lowest pinball loss before the freeze.

| Cap | Days promised | Late | Over 7 days late | Pinball loss |
|---|---|---|---|---|
[[cap_table]]

**Guarded designs:** see "The monitor".

## Results by period

### Before 15 January 2018

| Rule | Days promised | Added | Late | 95% range | Over 7 days late | Pinball loss | Worst month | Effort |
|---|---|---|---|---|---|---|---|---|
[[rule_table_early]]

### 15 January to 28 February 2018

| Rule | Days promised | Added | Late | 95% range | Over 7 days late | Pinball loss | Worst month | Effort |
|---|---|---|---|---|---|---|---|---|
[[rule_table_middle]]

This period has only [[middle.weeks]] weeks, so its ranges are rough. It holds the start of the slowdown described in the README.

### March to July 2018

| Rule | Days promised | Added | Late | 95% range | Over 7 days late | Pinball loss | Worst month | Effort |
|---|---|---|---|---|---|---|---|---|
[[rule_table_final]]

## Which weeks decide the number of added days?

| Orders bought | Orders | Late today | +1 | +2 | +3 | +5 | Rule picks |
|---|---|---|---|---|---|---|---|
[[choice_table]]

The answer moves between 1 and 3 with a few bad weeks in or out. In the slowest weeks even 5 days are not enough.

## Days added only in bad weeks

The alarm is the weekly monitor with one change: "usual" is the median delivery time of each state in the last half year. No model is involved. Its threshold was fixed on the freeze date.

| Rule | Period | Days promised | Late |
|---|---|---|---|
| Plus 5 days while the alarm is on | All | [[temp5.all.days]] | [[temp5.all.late]] |
| | Before 15 January | [[temp5.early.days]] | [[temp5.early.late]] |
| | 15 January to 28 February | [[temp5.middle.days]] | [[temp5.middle.late]] |
| | March to July | [[temp5.final.days]] | [[temp5.final.late]] |
| Plus 3 days while the alarm is on | All | [[temp3.all.days]] | [[temp3.all.late]] |

Against [[rec.name]], the 5-day version promises [[temp_vs_rec.days]] fewer days (range for the change [[temp_vs_rec.days_ci]]). The change in late orders is anywhere from [[temp_vs_rec.late_ci]] points. Pinball loss changes by [[temp_vs_rec.pin]] (range [[temp_vs_rec.pin_ci]]).

**Read it with care.** The alarm covers [[alarm.on]] of orders, its threshold was chosen on some of these months, and the idea came after the results were known.

## Direct comparisons, all months

Both rules are applied to the same orders. Values are the first rule minus the second.

| Rule | Against | Late, points | Late, relative | Days | Severe, points | Pinball loss |
|---|---|---|---|---|---|---|
[[pair_table]]

## Uncertainty

- **Ranges** come from drawing whole weeks again 1,000 times, because orders in one week share the same traffic.
- **Bad weeks come in runs.** Drawing runs of up to 8 weeks gives wider ranges. The pinball gain of the model over the simple rule then runs from [[block8]].
- **Single months:** leaving out any one month, the recommended rule cuts late orders by [[month_lo]] to [[month_hi]] points. Without Black Friday and February to March 2018 it is [[calm_rec]].
- **Meeting the target:** the best estimate for the recommended rule is [[rec.all.late]], range [[rec.all.late_ci]]. It meets [[target]] in [[rec.all.sure]] of redrawn histories. That is likely, not certain.
- **Few weeks.** No method can make [[all.weeks]] weeks tell more than they do. One more Black Friday could change the picture.

## What a clean confirmation needs

1. Rules, target and measures written down before the first order.
2. New orders only, at least 13 weeks and one busy season.
3. At least 45 days of waiting before the last orders are counted.
4. One analysis on the planned date.

## Reliability is not speed

A new date changes a label. For the recommended rule, [[rec.all.cleared]] late orders become on time, [[rec.all.new_late]] become late, and [[rec.all.still_late]] stay late. The parcels still take [[rec.all.actual]] days on average. A test checks that these counts equal the difference in late rates.

| | [[rec.name]] | [[cand.name]] | [[alone.name]] |
|---|---|---|---|
| Longer dates | [[rec.all.longer]] | [[cand.all.longer]] | [[alone.all.longer]] |
| Shorter dates | [[rec.all.shorter]] | [[cand.all.shorter]] | [[alone.all.shorter]] |
| On time anyway, but a longer date | [[rec.all.needless]] | [[cand.all.needless]] | [[alone.all.needless]] |
| Late, now on time | [[rec.all.cleared]] | [[cand.all.cleared]] | [[alone.all.cleared]] |
| On time, now late | [[rec.all.new_late]] | [[cand.all.new_late]] | [[alone.all.new_late]] |

## Regions

The model, only to extend. States with fewer than 300 scored orders are not shown.

| State | Orders | Late now | Late after | Change (95% range) | Severe | Days added: middle / 90% / 95% | Over 7 days | Over 14 days | Advice |
|---|---|---|---|---|---|---|---|---|---|
[[cand.region_table]]

**Rule for the advice:** "Test" needs at least 1,000 orders, a range that excludes no effect, and at most 2 days added on average. "Test and watch sales" is the same with more days. Everything else is "withhold". The limits are my assumptions.

A rule that only extends dates cannot raise the late rate in any state. The model alone can, and does in [[alone.all.states_worse]] of [[alone.all.states_n]].

## The monitor

Each Monday it takes the parcels whose predicted middle date fell in the past week and counts those that had not arrived. It compares the share with eight earlier weeks, leaving out the latest two and any week in alarm. The second guarded design adds [[extra]] days while it is on.

In March 2018 this cut late orders from [[mar_w]] to [[mar_p]]. From April to July they went from [[oth_w]] to [[oth_p]]. Over all months the pinball gain is [[guard_all]] (range [[guard_all_ci]]), but its settings come from the early months. From March to July alone it is [[guard_fin]] (range [[guard_fin_ci]]).

## Features

| Feature | Source | Known at checkout? | If missing | Why it matters |
|---|---|---|---|---|
| Distance | Postcodes of customer and seller | Yes | Model handles it | Longer routes take longer |
| Customer state, seller state | Order, seller | Yes | Never missing | Regional networks differ |
| Same state | The two states | Yes | Never missing | Local parcels are faster |
| Weight, volume | Product catalog | Yes, if the seller filled it in | Model handles it | Large parcels move differently |
| Freight | Shown to the buyer | Yes | Never missing | Reflects route and service |
| Order value, items, sellers | Basket | Yes | Never missing | Several parcels must all arrive |
| Weekday | Clock | Yes | Never missing | Weekends delay the handover |
| Seller's recent handling time | Deliveries in the 60 days before the month | Yes | Model handles it | Slow sellers stay slow |
| Route's recent median and 90% time | Same, at least 20 orders | Yes | Model handles it | Captures present conditions |
| **Shipping limit allowed to the seller** | Order item | **Doubtful** | Never missing | Used by version 1 only |

The shipping limit moves with Olist's own promise. Within the same states and month, one more day of limit goes with [[limit_link]] more days of promise (explained variance rises from [[limit_r2]]). Approval, handover and delivery times are never used.

The extend-only rule also needs Olist's own date at checkout. That is available, because the customer sees it.

## Sellers

A flag means at least 95% certainty that the true rate of missed deadlines is more than twice the average. Flags set with data up to March 2018 were checked on later orders: [[fw_later]] missed deadlines against [[fw_other]] for the others. The same sellers had [[fw_past]] before, so expect part of any gain to come by itself. Only [[st_both]] of [[st_first]] flags repeat between two four-month periods. Refresh the list often.

## Repeat purchase

| Definition | Days | Late first orders | Back: late | Back: on time | Odds ratio (95% range) |
|---|---|---|---|---|---|
[[repeat_table]]

The survival model gives a hazard ratio of [[hr]] ([[hr_lo]] to [[hr_hi]], p = [[hr_p]]).

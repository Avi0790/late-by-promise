# Methodology

## Periods

| Period | Orders bought | Used for |
|---|---|---|
| Learning | from January 2017 | Fitting. Each month uses orders at least 45 days old |
| Development | 1 September 2017 to 14 January 2018 | Choosing every setting |
| Freeze | 1 March 2018 | Target and settings are written to `config/policy.json` |
| Final test | 1 March to 31 July 2018 | Scoring |

The development period ends 45 days before the freeze, so its outcomes were known by then.

## Target

At most [[target]] late. The rule for the target was: no worse than Olist itself, measured on outcomes known at the freeze, rounded to a whole percent.

## Rules compared

1. **Olist's dates:** the promise each customer saw.
2. **One number for everyone:** the target quantile of recent delivery times.
3. **By customer state,** and 4. **by route:** the same within groups that have at least 50 and 100 orders. Smaller groups use the wider one.
5. **Version 1 model:** gradient boosting for the target quantile.
6. **Guarded designs:** the checkout-safe model with safety rules. The first adds a monthly correction. The second adds [[extra]] days while a weekly monitor is in alarm.

On development data:

| Rule | Days promised | Late | Pinball loss |
|---|---|---|---|
[[dev_table]]

Pinball loss chooses between settings because it is lowest, on average, for the true quantile. A rule cannot win by promising very long dates.

## Results by state

| State | Orders | Late: Olist | Late: model | Late: guarded | Days: Olist | Days: model |
|---|---|---|---|---|---|---|
[[state_table]]

States with fewer than 300 orders in the final test are not shown. I tested separate corrections by state on development data. They did not improve the second design, so it has none.

## The monitor

Each Monday it takes the parcels whose predicted middle date fell in the past week and counts those that had not arrived. The answer is known on that date, so nothing has to be waited for. It compares the share with eight earlier weeks, leaving out the latest two and any week in alarm.

| Period | Without monitor: late | With monitor: late | Without: pinball | With: pinball |
|---|---|---|---|---|
| March 2018 | [[mar_w]] | [[mar_p]] | [[mar_w_pin]] | [[mar_p_pin]] |
| April to July 2018 | [[oth_w]] | [[oth_p]] | [[oth_w_pin]] | [[oth_p_pin]] |

It helps in a disruption and costs a little afterwards. Overall the difference is [[guard_pin]] (range [[guard_pin_ci]]), which includes zero.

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
| **Shipping limit allowed to the seller** | Order item | **Doubtful** | Never missing | Left out of the checkout-safe model |

The shipping limit is doubtful because it moves with Olist's own promise. Within the same states and month, one more day of limit goes with [[limit_link]] more days of promise (explained variance rises from [[limit_r2]]). Approval, handover and delivery times are never used.

## Uncertainty

- **Rules:** whole weeks are drawn again 1,000 times, and both rules are compared on the same orders.
- **States and distance:** the same method, for groups with at least 300 orders.
- **Routes and sellers:** a beta-binomial model pulls small groups toward the average.
- **Page filters:** Wilson ranges, which treat orders as independent. In bad weeks the true range is wider.
- **10% to 90% range of the model:** asked for 80%, got [[band_got]].

## Sellers

A flag means at least 95% certainty that the true rate is more than twice the average. Flags set with data up to March 2018 were checked on later orders: [[fw_later]] missed deadlines against [[fw_other]] for the others. The same sellers had [[fw_past]] before, so expect part of any gain to come by itself. Between two four-month periods the ranking agrees well ([[rank_cor]]) for [[st_n]] sellers with enough orders in both, but only [[st_both]] of [[st_first]] flags repeat. Refresh the list often.

## Repeat purchase

| Definition | Days | Late first orders | Back: late | Back: on time | Odds ratio (95% range) |
|---|---|---|---|---|---|
[[repeat_table]]

The survival model gives a hazard ratio of [[hr]] ([[hr_lo]] to [[hr_hi]], p = [[hr_p]]).

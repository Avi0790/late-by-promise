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

At most 6% late. The rule for the target was: no worse than Olist itself, measured on outcomes known at the freeze, rounded to a whole percent.

## Rules compared

1. **Olist's dates:** the promise each customer saw.
2. **One number for everyone:** the target quantile of recent delivery times.
3. **By customer state,** and 4. **by route:** the same within groups that have at least 50 and 100 orders. Smaller groups use the wider one.
5. **Version 1 model:** gradient boosting for the target quantile.
6. **Guarded designs:** the checkout-safe model with safety rules. The first adds a monthly correction. The second adds 10 days while a weekly monitor is in alarm.

On development data:

| Rule | Days promised | Late | Pinball loss |
|---|---|---|---|
| Olist's dates | 25.0 | 7.3% | 1.42 |
| One number for everyone | 23.8 | 11.0% | 1.72 |
| Quantile by customer state | 21.8 | 12.2% | 1.63 |
| Quantile by route | 21.5 | 12.5% | 1.63 |
| Version 1 model | 20.5 | 13.5% | 1.59 |

Pinball loss chooses between settings because it is lowest, on average, for the true quantile. A rule cannot win by promising very long dates.

## Results by state

| State | Orders | Late: Olist | Late: model | Late: guarded | Days: Olist | Days: model |
|---|---|---|---|---|---|---|
| SP | 14,558 | 4.0% | 3.5% | 1.9% | 18.9 | 17.8 |
| RJ | 3,890 | 10.8% | 6.7% | 3.3% | 30.9 | 38.3 |
| MG | 3,743 | 7.3% | 6.4% | 2.1% | 24.5 | 23.5 |
| RS | 1,714 | 6.4% | 4.7% | 2.0% | 29.1 | 31.8 |
| PR | 1,678 | 4.9% | 4.1% | 2.0% | 24.5 | 22.4 |
| BA | 1,131 | 16.5% | 5.5% | 3.3% | 28.4 | 36.8 |
| SC | 1,118 | 6.2% | 1.6% | 0.6% | 26.0 | 31.6 |
| DF | 745 | 6.8% | 3.8% | 1.6% | 23.8 | 24.3 |
| ES | 650 | 17.2% | 7.4% | 4.2% | 24.7 | 31.7 |
| GO | 626 | 7.5% | 3.7% | 2.1% | 26.1 | 29.8 |
| PE | 546 | 10.8% | 4.9% | 3.3% | 29.1 | 37.6 |
| CE | 417 | 18.9% | 11.3% | 5.0% | 29.9 | 39.0 |

States with fewer than 300 orders in the final test are not shown. I tested separate corrections by state on development data. They did not improve the second design, so it has none.

## The monitor

Each Monday it takes the parcels whose predicted middle date fell in the past week and counts those that had not arrived. The answer is known on that date, so nothing has to be waited for. It compares the share with eight earlier weeks, leaving out the latest two and any week in alarm.

| Period | Without monitor: late | With monitor: late | Without: pinball | With: pinball |
|---|---|---|---|---|
| March 2018 | 14.7% | 4.5% | 1.80 | 1.48 |
| April to July 2018 | 2.0% | 1.8% | 1.13 | 1.19 |

It helps in a disruption and costs a little afterwards. Overall the difference is -0.03 (range -0.14 to +0.07), which includes zero.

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

The shipping limit is doubtful because it moves with Olist's own promise. Within the same states and month, one more day of limit goes with 0.5 more days of promise (explained variance rises from 0.43 to 0.51). Approval, handover and delivery times are never used.

## Uncertainty

- **Rules:** whole weeks are drawn again 1,000 times, and both rules are compared on the same orders.
- **States and distance:** the same method, for groups with at least 300 orders.
- **Routes and sellers:** a beta-binomial model pulls small groups toward the average.
- **Page filters:** Wilson ranges, which treat orders as independent. In bad weeks the true range is wider.
- **10% to 90% range of the model:** asked for 80%, got 81.3%.

## Sellers

A flag means at least 95% certainty that the true rate is more than twice the average. Flags set with data up to March 2018 were checked on later orders: 20% missed deadlines against 6% for the others. The same sellers had 38% before, so expect part of any gain to come by itself. Between two four-month periods the ranking agrees well (0.69) for 173 sellers with enough orders in both, but only 6 of 13 flags repeat. Refresh the list often.

## Repeat purchase

| Definition | Days | Late first orders | Back: late | Back: on time | Odds ratio (95% range) |
|---|---|---|---|---|---|
| main definition | 180 | 2,643 | 1.36% | 1.86% | 0.79 (0.56 to 1.10) |
| counting canceled orders too | 180 | 2,643 | 1.36% | 1.87% | 0.78 (0.56 to 1.10) |
| from purchase instead of delivery | 180 | 3,732 | 2.44% | 2.86% | 0.88 (0.70 to 1.09) |
| within 90 days | 90 | 5,203 | 0.79% | 1.17% | 0.74 (0.54 to 1.03) |
| within 270 days | 270 | 1,111 | 1.71% | 2.62% | 0.65 (0.41 to 1.04) |

The survival model gives a hazard ratio of 0.78 (0.62 to 0.98, p = 0.03).

# Methodology

## How every rule is scored

For each month from September 2017 to July 2018, dates are set using only what was known on its first day, and then compared with the real arrival. The model learns again each month from orders at least 45 days old. Orders still under way enter at their present age.

| Period | Orders | Weeks | Note |
|---|---|---|---|
| All | 67,855 | 49 | The main view |
| Early: before 15 January 2018 | 24,508 | 20 | Settings were chosen here |
| Middle: 15 January to 28 February 2018 | 10,545 | 7 | Used for no setting. The slowest weeks |
| Final: March to July 2018 | 32,802 | 23 | After the freeze on 1 March 2018 |

**This is retrospective.** I had seen these months in earlier versions, and the extend-only rule came after that. The word "test" in this project means "scored on orders the rule had not learned from". It does not mean an untouched validation set.

## The rules

| Rule | Role | Effort | Assumed cost, build / month (BRL) | Known at checkout |
|---|---|---|---|---|
| Olist's dates | What customers saw | none | 0 / 0 | yes |
| Olist's dates plus 1 day | Simple comparison | one setting | 3,000 / 0 | yes |
| Olist's dates plus 2 days | Simple comparison | one setting | 3,000 / 0 | yes |
| Olist's dates plus 3 days | Recommended for a pilot | one setting | 3,000 / 0 | yes |
| Olist's dates plus 5 days | Simple comparison | one setting | 3,000 / 0 | yes |
| Olist's dates plus days by state | Simple comparison | small table | 10,000 / 300 | yes |
| Model, only to extend a date | Runs unseen, next to the pilot | model | 60,000 / 2,500 | yes |
| Checkout-safe model alone | Checkout-safe model on its own | model | 60,000 / 2,500 | yes |
| Version 1 model | Version 1, kept for comparison | model | 60,000 / 2,500 | doubtful |
| One number for everyone | Simple comparison | one setting | 3,000 / 0 | yes |
| Quantile by customer state | Simple comparison | small table | 10,000 / 300 | yes |
| Quantile by route | Simple comparison | small table | 10,000 / 300 | yes |
| First guarded design | Tried, not recommended | model and monitor | 80,000 / 3,500 | yes |
| Second guarded design | Tried, not recommended | model and monitor | 80,000 / 3,500 | yes |

**Target:** at most 6% late. It is Olist's own late rate on outcomes known at the freeze, rounded.

**Added days:** 1, 2, 3 and 5 were fixed before scoring. The pilot number is the fewest that reach the target. At the freeze the rule chose 2, which then had 5.8% late from March to July and 6.4% over all months. With all months known it chooses 3. If no tried number reaches the target, the rule returns "no eligible number" and the build stops. It does not fall back to the largest.

**Days by state:** each month, the days each state would have needed in the last half year. Never negative.

**Model, only to extend:** the date is the later of Olist's and the model's, at most 14 days later. The cap had the lowest pinball loss before the freeze.

| Cap | Days promised | Late | Over 7 days late | Pinball loss |
|---|---|---|---|---|
| 3 days | 25.5 | 6.8% | 3.1% | 1.46 |
| 5 days | 26.0 | 6.3% | 2.9% | 1.44 |
| 7 days | 26.3 | 6.0% | 2.7% | 1.43 |
| 10 days | 26.6 | 5.7% | 2.6% | 1.43 |
| 14 days | 26.9 | 5.6% | 2.6% | 1.43 |
| no cap | 27.0 | 5.6% | 2.6% | 1.43 |

**Guarded designs:** see "The monitor".

## Results by period

### Before 15 January 2018

| Rule | Days promised | Added | Late | 95% range | Over 7 days late | Pinball loss | Worst month | Effort |
|---|---|---|---|---|---|---|---|---|
| Olist's dates | 25.0 | +0.0 | 7.3% | 4.6 to 10.1% | 3.3% | 1.46 | 12.4% | none |
| Olist's dates plus 1 day | 26.0 | +1.0 | 6.4% | 3.9 to 8.9% | 3.0% | 1.44 | 10.9% | one setting |
| Olist's dates plus 2 days | 27.0 | +2.0 | 5.8% | 3.6 to 8.0% | 2.7% | 1.44 | 9.9% | one setting |
| **Olist's dates plus 3 days** | 28.0 | +3.0 | 5.3% | 3.2 to 7.3% | 2.5% | 1.44 | 9.0% | one setting |
| Olist's dates plus 5 days | 30.0 | +5.0 | 4.3% | 2.6 to 6.1% | 2.2% | 1.46 | 7.5% | one setting |
| Olist's dates plus days by state | 25.3 | +0.3 | 7.1% | 4.4 to 9.8% | 3.2% | 1.45 | 12.1% | small table |
| **Model, only to extend a date** | 25.9 | +1.0 | 6.4% | 3.7 to 9.0% | 2.9% | 1.42 | 11.0% | model |
| Checkout-safe model alone | 20.8 | -4.2 | 13.1% | 8.6 to 16.7% | 5.3% | 1.64 | 19.9% | model |
| Version 1 model | 20.5 | -4.5 | 13.5% | 8.7 to 17.5% | 5.4% | 1.63 | 20.4% | model |
| One number for everyone | 23.8 | -1.2 | 11.0% | 7.7 to 13.7% | 5.2% | 1.76 | 17.1% | one setting |
| Quantile by customer state | 21.8 | -3.2 | 12.2% | 8.2 to 15.5% | 5.1% | 1.67 | 19.0% | small table |
| Quantile by route | 21.5 | -3.5 | 12.5% | 8.5 to 15.8% | 5.2% | 1.67 | 19.3% | small table |
| First guarded design | 23.3 | -1.7 | 9.1% | 6.9 to 10.8% | 3.4% | 1.42 | 13.3% | model and monitor |
| Second guarded design | 26.8 | +1.9 | 5.7% | 4.4 to 6.8% | 2.3% | 1.36 | 8.4% | model and monitor |

### 15 January to 28 February 2018

| Rule | Days promised | Added | Late | 95% range | Over 7 days late | Pinball loss | Worst month | Effort |
|---|---|---|---|---|---|---|---|---|
| Olist's dates | 25.6 | +0.0 | 11.5% | 7.8 to 16.0% | 5.8% | 1.99 | 14.1% | none |
| Olist's dates plus 1 day | 26.6 | +1.0 | 10.5% | 6.9 to 14.7% | 5.2% | 1.93 | 13.0% | one setting |
| Olist's dates plus 2 days | 27.6 | +2.0 | 9.6% | 6.3 to 13.5% | 4.8% | 1.89 | 11.9% | one setting |
| **Olist's dates plus 3 days** | 28.6 | +3.0 | 8.8% | 5.6 to 12.5% | 4.4% | 1.85 | 11.0% | one setting |
| Olist's dates plus 5 days | 30.6 | +5.0 | 7.4% | 4.5 to 10.6% | 3.9% | 1.80 | 9.3% | one setting |
| Olist's dates plus days by state | 27.1 | +1.4 | 9.5% | 6.7 to 12.7% | 4.6% | 1.76 | 11.0% | small table |
| **Model, only to extend a date** | 27.1 | +1.5 | 8.9% | 6.5 to 11.9% | 4.4% | 1.73 | 10.4% | model |
| Checkout-safe model alone | 22.7 | -2.9 | 14.4% | 12.7 to 16.6% | 6.5% | 1.89 | 14.8% | model |
| Version 1 model | 22.6 | -3.0 | 14.8% | 13.1 to 16.9% | 6.6% | 1.90 | 14.9% | model |
| One number for everyone | 26.1 | +0.5 | 12.7% | 11.1 to 14.6% | 6.8% | 2.14 | 13.2% | one setting |
| Quantile by customer state | 23.6 | -2.0 | 14.8% | 13.3 to 16.7% | 6.7% | 2.00 | 15.7% | small table |
| Quantile by route | 23.5 | -2.1 | 14.4% | 13.1 to 16.1% | 6.6% | 1.94 | 15.6% | small table |
| First guarded design | 28.2 | +2.6 | 8.6% | 6.4 to 10.8% | 3.8% | 1.63 | 13.0% | model and monitor |
| Second guarded design | 32.7 | +7.1 | 4.7% | 3.6 to 6.1% | 2.3% | 1.59 | 5.2% | model and monitor |

This period has only 7 weeks, so its ranges are rough. It holds the start of the slowdown described in the README.

### March to July 2018

| Rule | Days promised | Added | Late | 95% range | Over 7 days late | Pinball loss | Worst month | Effort |
|---|---|---|---|---|---|---|---|---|
| Olist's dates | 23.8 | +0.0 | 7.2% | 4.6 to 10.3% | 3.2% | 1.42 | 19.0% | none |
| Olist's dates plus 1 day | 24.8 | +1.0 | 6.3% | 4.0 to 9.1% | 2.8% | 1.41 | 16.9% | one setting |
| Olist's dates plus 2 days | 25.8 | +2.0 | 5.8% | 3.6 to 8.3% | 2.5% | 1.40 | 15.6% | one setting |
| **Olist's dates plus 3 days** | 26.8 | +3.0 | 5.2% | 3.2 to 7.6% | 2.2% | 1.40 | 14.4% | one setting |
| Olist's dates plus 5 days | 28.8 | +5.0 | 4.2% | 2.6 to 6.2% | 1.8% | 1.43 | 11.8% | one setting |
| Olist's dates plus days by state | 27.6 | +3.8 | 5.2% | 3.2 to 7.8% | 2.0% | 1.41 | 15.1% | small table |
| **Model, only to extend a date** | 27.5 | +3.7 | 3.9% | 2.2 to 6.2% | 1.7% | 1.34 | 12.8% | model |
| Checkout-safe model alone | 25.5 | +1.7 | 4.7% | 2.8 to 7.2% | 2.0% | 1.28 | 14.7% | model |
| Version 1 model | 25.4 | +1.6 | 4.8% | 2.7 to 7.4% | 2.0% | 1.26 | 15.5% | model |
| One number for everyone | 31.3 | +7.5 | 4.3% | 2.3 to 6.7% | 2.1% | 1.65 | 13.7% | one setting |
| Quantile by customer state | 28.2 | +4.4 | 4.3% | 2.5 to 6.7% | 1.7% | 1.39 | 13.8% | small table |
| Quantile by route | 27.7 | +3.9 | 4.4% | 2.6 to 6.6% | 1.7% | 1.36 | 13.4% | small table |
| First guarded design | 33.7 | +9.8 | 1.6% | 1.0 to 2.3% | 0.7% | 1.49 | 4.4% | model and monitor |
| Second guarded design | 28.6 | +4.8 | 2.4% | 1.8 to 3.0% | 0.9% | 1.25 | 4.5% | model and monitor |

## Which weeks decide the number of added days?

| Orders bought | Orders | Late today | +1 | +2 | +3 | +5 | Rule picks |
|---|---|---|---|---|---|---|---|
| All eleven months | 67,855 | 7.9% | 7.0% | 6.4% | 5.8% | 4.7% | +3 |
| Before 15 January 2018 | 24,508 | 7.3% | 6.4% | 5.8% | 5.3% | 4.3% | +2 |
| 15 January to 28 February 2018 | 10,545 | 11.5% | 10.5% | 9.6% | 8.8% | 7.4% | none eligible |
| March to July 2018 | 32,802 | 7.2% | 6.3% | 5.8% | 5.2% | 4.2% | +2 |
| Without 15 January to 28 February | 57,310 | 7.2% | 6.3% | 5.8% | 5.2% | 4.2% | +2 |
| Without Black Friday (20 November to 3 December 2017) | 62,894 | 7.3% | 6.4% | 5.9% | 5.3% | 4.3% | +2 |
| Without 12 February to 31 March 2018 | 56,658 | 5.8% | 5.0% | 4.6% | 4.1% | 3.3% | +1 |

The answer moves between 1 and 3 with a few bad weeks in or out. In the slowest weeks even 5 days are not enough.

## Days added only in bad weeks

The alarm is the weekly monitor with one change: "usual" is the median delivery time of each state in the last half year. No model is involved. Its threshold was fixed on the freeze date.

| Rule | Period | Days promised | Late |
|---|---|---|---|
| Plus 5 days while the alarm is on | All | 26.8 | 6.0% |
| | Before 15 January | 27.0 | 6.2% |
| | 15 January to 28 February | 30.6 | 7.4% |
| | March to July | 25.4 | 5.4% |
| Plus 3 days while the alarm is on | All | 25.9 | 6.6% |

Against Olist's dates plus 3 days, the 5-day version promises 0.7 fewer days (range for the change -1.5 to +0.0). The change in late orders is anywhere from -0.4 to +0.8 points. Pinball loss changes by -0.04 (range -0.08 to -0.00).

**Read it with care.** The alarm covers 45% of orders, its threshold was chosen on some of these months, and the idea came after the results were known.

## Direct comparisons, all months

Both rules are applied to the same orders. Values are the first rule minus the second.

| Rule | Against | Late, points | Late, relative | Days | Severe, points | Pinball loss |
|---|---|---|---|---|---|---|
| Olist's dates plus 3 days | Olist's dates | -2.1 (-2.6 to -1.6) | -27 (-29 to -25) | +3.0 (+3.0 to +3.0) | -1.0 (-1.3 to -0.7) | -0.03 (-0.09 to +0.02) |
| Olist's dates plus 3 days | Olist's dates plus 1 day | -1.2 (-1.5 to -0.9) | -17 (-19 to -16) | +2.0 (+2.0 to +2.0) | -0.6 (-0.7 to -0.4) | -0.01 (-0.05 to +0.02) |
| Olist's dates plus 3 days | Olist's dates plus 2 days | -0.6 (-0.7 to -0.4) | -9 (-11 to -8) | +1.0 (+1.0 to +1.0) | -0.3 (-0.4 to -0.2) | -0.00 (-0.02 to +0.01) |
| Olist's dates plus 3 days | Olist's dates plus 5 days | +1.1 (+0.8 to +1.4) | +22 (+20 to +27) | -2.0 (-2.0 to -2.0) | +0.4 (+0.3 to +0.6) | -0.01 (-0.04 to +0.02) |
| Olist's dates plus 3 days | Olist's dates plus days by state | -0.8 (-1.2 to -0.4) | -12 (-17 to -7) | +0.9 (+0.3 to +1.4) | -0.2 (-0.4 to +0.0) | +0.01 (-0.03 to +0.04) |
| Olist's dates plus 3 days | Model, only to extend a date | +0.2 (-0.3 to +0.7) | +4 (-5 to +16) | +0.6 (+0.0 to +1.2) | +0.1 (-0.1 to +0.3) | +0.06 (+0.03 to +0.10) |
| Olist's dates plus 3 days | Quantile by customer state | -3.0 (-4.6 to -1.3) | -34 (-46 to -19) | +2.3 (+0.8 to +3.9) | -1.1 (-1.7 to -0.4) | -0.10 (-0.18 to -0.00) |
| Olist's dates plus 3 days | Quantile by route | -3.1 (-4.7 to -1.4) | -35 (-47 to -20) | +2.7 (+1.2 to +4.2) | -1.1 (-1.7 to -0.4) | -0.08 (-0.17 to +0.02) |
| Model, only to extend a date | Olist's dates | -2.3 (-3.1 to -1.6) | -29 (-38 to -23) | +2.4 (+1.8 to +3.0) | -1.1 (-1.5 to -0.7) | -0.09 (-0.17 to -0.02) |
| Model, only to extend a date | Olist's dates plus 1 day | -1.4 (-2.0 to -0.8) | -20 (-29 to -13) | +1.4 (+0.8 to +2.0) | -0.6 (-1.0 to -0.3) | -0.07 (-0.14 to -0.02) |
| Model, only to extend a date | Olist's dates plus 2 days | -0.8 (-1.4 to -0.2) | -12 (-22 to -4) | +0.4 (-0.2 to +1.0) | -0.4 (-0.6 to -0.1) | -0.06 (-0.11 to -0.02) |
| Model, only to extend a date | Olist's dates plus 3 days | -0.2 (-0.7 to +0.3) | -3 (-14 to +6) | -0.6 (-1.2 to -0.0) | -0.1 (-0.3 to +0.1) | -0.06 (-0.10 to -0.03) |
| Model, only to extend a date | Olist's dates plus 5 days | +0.9 (+0.3 to +1.4) | +18 (+7 to +30) | -2.6 (-3.2 to -2.0) | +0.3 (+0.1 to +0.6) | -0.07 (-0.10 to -0.03) |
| Model, only to extend a date | Olist's dates plus days by state | -1.0 (-1.3 to -0.7) | -15 (-22 to -11) | +0.2 (-0.2 to +0.6) | -0.3 (-0.4 to -0.2) | -0.05 (-0.07 to -0.03) |
| Model, only to extend a date | Quantile by customer state | -3.2 (-4.4 to -2.0) | -37 (-46 to -27) | +1.7 (+0.6 to +2.7) | -1.2 (-1.7 to -0.6) | -0.16 (-0.22 to -0.09) |
| Model, only to extend a date | Quantile by route | -3.3 (-4.4 to -2.1) | -37 (-46 to -27) | +2.1 (+1.0 to +3.0) | -1.2 (-1.7 to -0.7) | -0.13 (-0.20 to -0.07) |
| Checkout-safe model alone | Olist's dates | +1.3 (-0.3 to +2.8) | +17 (-5 to +40) | -1.2 (-2.4 to +0.2) | +0.3 (-0.4 to +0.9) | -0.02 (-0.11 to +0.08) |
| Checkout-safe model alone | Olist's dates plus 1 day | +2.2 (+0.6 to +3.7) | +32 (+9 to +59) | -2.2 (-3.4 to -0.8) | +0.7 (+0.0 to +1.4) | +0.00 (-0.09 to +0.09) |
| Checkout-safe model alone | Olist's dates plus 2 days | +2.9 (+1.2 to +4.4) | +45 (+19 to +74) | -3.2 (-4.4 to -1.8) | +1.0 (+0.3 to +1.7) | +0.01 (-0.07 to +0.10) |
| Checkout-safe model alone | Olist's dates plus 3 days | +3.4 (+1.8 to +4.9) | +59 (+32 to +93) | -4.2 (-5.4 to -2.8) | +1.3 (+0.5 to +1.9) | +0.02 (-0.07 to +0.11) |
| Checkout-safe model alone | Olist's dates plus 5 days | +4.5 (+2.8 to +6.1) | +95 (+63 to +140) | -6.2 (-7.4 to -4.8) | +1.7 (+1.0 to +2.4) | +0.01 (-0.10 to +0.10) |
| Checkout-safe model alone | Olist's dates plus days by state | +2.7 (+1.3 to +3.9) | +41 (+21 to +63) | -3.3 (-4.3 to -2.3) | +1.0 (+0.5 to +1.6) | +0.02 (-0.06 to +0.09) |
| Checkout-safe model alone | Model, only to extend a date | +3.6 (+2.5 to +4.7) | +65 (+47 to +89) | -3.5 (-4.3 to -2.7) | +1.3 (+0.8 to +1.9) | +0.08 (-0.00 to +0.15) |
| Checkout-safe model alone | Quantile by customer state | +0.4 (+0.0 to +0.8) | +5 (+0 to +9) | -1.8 (-2.3 to -1.4) | +0.2 (-0.0 to +0.4) | -0.08 (-0.12 to -0.04) |
| Checkout-safe model alone | Quantile by route | +0.4 (+0.0 to +0.7) | +4 (+0 to +7) | -1.5 (-1.9 to -1.1) | +0.2 (-0.0 to +0.4) | -0.06 (-0.10 to -0.02) |

## Uncertainty

- **Ranges** come from drawing whole weeks again 1,000 times, because orders in one week share the same traffic.
- **Bad weeks come in runs.** Drawing runs of up to 8 weeks gives wider ranges. The pinball gain of the model over the simple rule then runs from -0.12 to -0.00.
- **Single months:** leaving out any one month, the recommended rule cuts late orders by 1.8 to 2.3 points. Without Black Friday and February to March 2018 it is 1.5.
- **Meeting the target:** the best estimate for the recommended rule is 5.8%, range 4.3% to 7.5%. It meets 6% in 63% of redrawn histories. That is likely, not certain.
- **Few weeks.** No method can make 49 weeks tell more than they do. One more Black Friday could change the picture.

## What a clean confirmation needs

1. Rules, target and measures written down before the first order.
2. New orders only, at least 13 weeks and one busy season.
3. At least 45 days of waiting before the last orders are counted.
4. One analysis on the planned date.

## Reliability is not speed

A new date changes a label. For the recommended rule, 1,439 late orders become on time, 0 become late, and 3,930 stay late. The parcels still take 13.0 days on average. A test checks that these counts equal the difference in late rates.

| | Olist's dates plus 3 days | Model, only to extend a date | Checkout-safe model alone |
|---|---|---|---|
| Longer dates | 100% | 39% | 39% |
| Shorter dates | 0% | 0% | 56% |
| On time anyway, but a longer date | 92% | 34% | 34% |
| Late, now on time | 1,439 | 1,574 | 1,600 |
| On time, now late | 0 | 0 | 2,498 |

## Regions

The model, only to extend. States with fewer than 300 scored orders are not shown.

| State | Orders | Late now | Late after | Change (95% range) | Severe | Days added: middle / 90% / 95% | Over 7 days | Over 14 days | Advice |
|---|---|---|---|---|---|---|---|---|---|
| SP | 28,657 | 4.4% | 3.4% | -1.0 (-1.5 to -0.7) | -0.3 | 0 / 5 / 7 | 4% | 0% | Test: clear drop, short extension |
| RJ | 8,622 | 15.6% | 11.9% | -3.7 (-5.3 to -2.2) | -2.6 | 1 / 14 / 14 | 28% | 0% | Test and watch sales: clear drop, but dates grow by more than 2 days on average |
| MG | 8,005 | 5.8% | 4.5% | -1.3 (-2.2 to -0.5) | -0.5 | 0 / 5 / 8 | 5% | 0% | Test: clear drop, short extension |
| RS | 3,648 | 7.6% | 5.9% | -1.7 (-2.6 to -0.9) | -1.1 | 0 / 9 / 12 | 14% | 0% | Test and watch sales: clear drop, but dates grow by more than 2 days on average |
| PR | 3,383 | 5.1% | 3.9% | -1.2 (-2.0 to -0.5) | -0.4 | 0 / 4 / 7 | 4% | 0% | Test: clear drop, short extension |
| SC | 2,490 | 9.3% | 5.9% | -3.4 (-5.1 to -1.8) | -1.1 | 1 / 11 / 14 | 20% | 0% | Test and watch sales: clear drop, but dates grow by more than 2 days on average |
| BA | 2,323 | 14.9% | 7.1% | -7.8 (-10.5 to -5.6) | -3.6 | 5 / 14 / 14 | 38% | 0% | Test and watch sales: clear drop, but dates grow by more than 2 days on average |
| DF | 1,522 | 7.2% | 4.8% | -2.4 (-3.7 to -1.2) | -0.7 | 0 / 6 / 9 | 7% | 0% | Test: clear drop, short extension |
| ES | 1,413 | 13.7% | 8.4% | -5.3 (-8.2 to -3.1) | -2.1 | 1 / 14 / 14 | 23% | 0% | Test and watch sales: clear drop, but dates grow by more than 2 days on average |
| GO | 1,384 | 7.9% | 5.0% | -3.0 (-4.6 to -1.6) | -0.7 | 1 / 9 / 12 | 14% | 0% | Test and watch sales: clear drop, but dates grow by more than 2 days on average |
| PE | 1,146 | 10.0% | 5.8% | -4.3 (-6.1 to -2.7) | -2.8 | 6 / 14 / 14 | 42% | 0% | Test and watch sales: clear drop, but dates grow by more than 2 days on average |
| CE | 897 | 17.7% | 12.3% | -5.5 (-7.5 to -3.2) | -3.8 | 4 / 14 / 14 | 37% | 0% | Withhold: fewer than 1,000 orders |
| MT | 643 | 7.0% | 5.4% | -1.6 (-2.9 to -0.6) | -0.5 | 0 / 7 / 10 | 10% | 0% | Withhold: fewer than 1,000 orders |
| PA | 630 | 15.4% | 12.9% | -2.5 (-4.3 to -1.2) | -1.7 | 0 / 13 / 14 | 18% | 0% | Withhold: fewer than 1,000 orders |
| MS | 519 | 11.0% | 8.3% | -2.7 (-4.8 to -1.1) | -0.6 | 0 / 9 / 13 | 14% | 0% | Withhold: fewer than 1,000 orders |
| MA | 499 | 23.0% | 10.6% | -12.4 (-16.8 to -8.5) | -5.6 | 6 / 14 / 14 | 46% | 0% | Withhold: fewer than 1,000 orders |
| PB | 358 | 10.6% | 5.6% | -5.0 (-7.5 to -2.8) | -2.2 | 5 / 13 / 14 | 34% | 0% | Withhold: fewer than 1,000 orders |
| RN | 338 | 10.4% | 5.9% | -4.4 (-6.9 to -2.1) | -2.7 | 7 / 14 / 14 | 45% | 0% | Withhold: fewer than 1,000 orders |
| PI | 337 | 18.4% | 9.8% | -8.6 (-12.7 to -4.5) | -3.0 | 1 / 14 / 14 | 29% | 0% | Withhold: fewer than 1,000 orders |

**Rule for the advice:** "Test" needs at least 1,000 orders, a range that excludes no effect, and at most 2 days added on average. "Test and watch sales" is the same with more days. Everything else is "withhold". The limits are my assumptions.

A rule that only extends dates cannot raise the late rate in any state. The model alone can, and does in 9 of 19.

## The monitor

Each Monday it takes the parcels whose predicted middle date fell in the past week and counts those that had not arrived. It compares the share with eight earlier weeks, leaving out the latest two and any week in alarm. The second guarded design adds 10 days while it is on.

In March 2018 this cut late orders from 14.7% to 4.5%. From April to July they went from 2.0% to 1.8%. Over all months the pinball gain is -0.16 (range -0.28 to -0.04), but its settings come from the early months. From March to July alone it is -0.03 (range -0.14 to +0.07).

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

The shipping limit moves with Olist's own promise. Within the same states and month, one more day of limit goes with 0.5 more days of promise (explained variance rises from 0.43 to 0.51). Approval, handover and delivery times are never used.

The extend-only rule also needs Olist's own date at checkout. That is available, because the customer sees it.

## Sellers

A flag means at least 95% certainty that the true rate of missed deadlines is more than twice the average. Flags set with data up to March 2018 were checked on later orders: 20% missed deadlines against 6% for the others. The same sellers had 38% before, so expect part of any gain to come by itself. Only 6 of 13 flags repeat between two four-month periods. Refresh the list often.

## Repeat purchase

| Definition | Days | Late first orders | Back: late | Back: on time | Odds ratio (95% range) |
|---|---|---|---|---|---|
| main definition | 180 | 2,643 | 1.36% | 1.86% | 0.79 (0.56 to 1.10) |
| counting canceled orders too | 180 | 2,643 | 1.36% | 1.87% | 0.78 (0.56 to 1.10) |
| from purchase instead of delivery | 180 | 3,732 | 2.44% | 2.86% | 0.88 (0.70 to 1.09) |
| within 90 days | 90 | 5,203 | 0.79% | 1.17% | 0.74 (0.54 to 1.03) |
| within 270 days | 270 | 1,111 | 1.71% | 2.62% | 0.65 (0.41 to 1.04) |

The survival model gives a hazard ratio of 0.78 (0.62 to 0.98, p = 0.03).

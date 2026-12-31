# Experiment plan

**These are proposals. No experiment has been carried out.** Sizes use rates from Olist's history. Simulations check the size of a test, not whether an idea works.

## Experiment A: promise 3 more days

### The question

Do longer dates reduce missed promises without a harmful loss of sales?

| Item | Plan |
|---|---|
| Unit | Visitor, by a lasting ID, linked to the customer account at login. The same person always sees the same kind of date |
| Eligible | Visitors who see a delivery date for the first time during the test. Fixed at that moment, before anyone buys |
| Exposure | Seeing the date on a product or basket page, not buying |
| Control | Today's date |
| Treatment | Olist's dates plus 3 days |
| Main safety measure | Conversion: visitors who buy / **eligible visitors who saw a date** |
| Main benefit measure | Late orders / orders. Second view: late orders / eligible visitors |
| Also measured | Cancellations, support contacts, low reviews, repeat purchase after 180 days |

### Two tests, in this order

1. **Sales are not harmed.** Non-inferiority: the 95% range for the change in conversion must stay above the limit.
2. **Fewer late orders.** Tested only if the first holds, so the two tests share one 5% error rate.

### Size for late orders

Expected without a change: 7.9%. Two-sided 5%, power 80%.

| Smallest effect | Orders per group | Customers per group | Weeks |
|---|---|---|---|
| 1.0 points | 11,446 | 11,145 | 16.0 |
| 1.5 points | 4,928 | 4,799 | 6.9 |
| 2.0 points | 2,683 | 2,613 | 3.8 |
| 3.0 points | 1,112 | 1,083 | 1.6 |

These include two corrections:

- **Several orders per customer.** There are 1.03 orders per customer. Orders of one customer are alike (correlation 0.28), which raises the size by a factor of 1.017. Use standard errors grouped by customer.
- **Looking more than once.** Three planned looks raise the size by 4.5%.

With 1.5 points, 4,928 orders per group take about 7 weeks at 1,426 orders a week. When historical orders were dealt into two groups of that size, the difference was found 99% of the time, because the rule's effect in history is larger than 1.5 points.

### Size for conversion

Olist's conversion is not in the data, so these are examples. This part decides how long the test runs.

| Assumed conversion | Largest accepted fall | Visitors per group |
|---|---|---|
| 1% | 5% of it (0.05%) | 621,632 |
| 1% | 10% of it (0.10%) | 155,408 |
| 2% | 5% of it (0.10%) | 307,677 |
| 2% | 10% of it (0.20%) | 76,920 |
| 3% | 5% of it (0.15%) | 203,025 |
| 3% | 10% of it (0.30%) | 50,757 |

The simulator shows why the limit matters: with its example costs, a loss of 1.1% of sales cancels the gain. A limit of 5% would let through a loss that costs far more than the rule saves. **With that economics, a test can rule out a disaster, but not prove a profit.** Say so before the start.

### People who buy are not the same in both groups

If longer dates put off impatient buyers, the buyers left in the treated group are different. Late orders per order then compares unlike groups. So:

- Report late orders per eligible visitor too. Everyone assigned is counted there.
- Compare the mix of states, order values and distances between the groups of buyers.
- If the mixes differ, treat the result per order as descriptive.

### When to look and when to stop

- **Follow-up:** the last order is counted 45 days after purchase. An order not delivered by then is late.
- **Looks:** after a third, two thirds and all of the orders. Stop early for benefit only beyond z = 3.47, 2.45, 2.00 (O'Brien-Fleming limits). This keeps false alarms at 5% overall.
- **Harm:** check conversion every week. Stop if the whole 99% range lies below the limit.
- **Group sizes:** check daily with a chi-squared test. If p is below 0.001, find the fault before reading results.

### Add the model later

A third group with the model needs more orders, because it differs little from the simple rule. Run it unseen first and add it only if it wins on new orders.

## Experiment B: ask for the review after the parcel arrives

| Item | Plan |
|---|---|
| Question | Does asking later lower the share of low ratings? |
| Unit | Order, assigned by a hash of its ID on the planned survey day |
| Eligible | Orders not delivered on the morning of the planned survey day. This uses the delivery record at that hour, not the date alone |
| Control | Survey on the usual day |
| Treatment | Survey the day after confirmed delivery, or after 30 days if nothing arrives |
| Main measure | Orders with 1 or 2 stars / **all assigned orders** |
| Second measure | The same among customers who answer. It was 72% for such orders |

### Assigned is not the same as answered

Asking later can change who answers. Then a lower share among those who answer may only mean that unhappy customers stopped answering. So the main result counts every assigned order, and an order without an answer counts as "no low rating". Report the share that answers beside it.

### Size

Olist's file has a review for nearly every order, which is unusual. A real response rate may be much lower, so more orders must be assigned.

| Smallest effect | Answers per group | Assigned if 80% answer | If 60% | If 40% | Months, at 60% |
|---|---|---|---|---|---|
| 5 points | 1,335 | 1,669 | 2,225 | 3,338 | 22.3 |
| 8 points | 535 | 669 | 892 | 1,338 | 9.0 |
| 10 points | 347 | 434 | 579 | 868 | 5.8 |
| 15 points | 159 | 199 | 265 | 398 | 2.7 |

At 199 such orders a month, a 10-point effect takes about 5.8 months if 60% answer. In 4,000 simulated tests with 347 answers per group the effect was found 80% of the time, with 4.5% false alarms.

### How far could missing answers mislead?

Suppose those who answer show 10 points fewer low ratings. If everyone who stayed silent was unhappy in one group and happy in the other, the true difference among all orders could be anywhere here:

| Answer rate, control | Answer rate, treated | Difference among answers | Possible difference among all |
|---|---|---|---|
| 95% | 95% | -10 | -15 to -5 |
| 80% | 80% | -10 | -28 to +12 |
| 60% | 60% | -10 | -46 to +34 |
| 60% | 50% | -10 | -52 to +38 |

With 95% answering the direction is safe. With 60% it is not. So the plan has to include reminders, the same in both groups.

### Same-day cases

If the survey and the parcel share a date, the data does not show which came first. In the past this mattered: the gap is 0.9, 1.1 or 1.5 stars, depending on how those days are counted. The experiment must store the exact time of both.

## Both experiments

- Write the plan down before the start and report the result either way.
- Assumptions used above: past rates hold, orders of different customers are independent within a week, and assignment works. Check each one in the first week.

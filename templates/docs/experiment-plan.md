# Experiment plan

**These are proposals. No experiment has been carried out.** Sizes use rates from Olist's history. Simulations check the size of a test, not whether an idea works.

## Experiment A: promise [[pilot_days]] more days

### The question

Do longer dates reduce missed promises without a harmful loss of sales?

| Item | Plan |
|---|---|
| Unit | Visitor, by a lasting ID, linked to the customer account at login. The same person always sees the same kind of date |
| Eligible | Visitors who see a delivery date for the first time during the test. Fixed at that moment, before anyone buys |
| Exposure | Seeing the date on a product or basket page, not buying |
| Control | Today's date |
| Treatment | [[rec.name]] |
| Main safety measure | Conversion: visitors who buy / **eligible visitors who saw a date** |
| Main benefit measure | Late orders / orders. Second view: late orders / eligible visitors |
| Also measured | Cancellations, support contacts, low reviews, repeat purchase after 180 days |

### Two tests, in this order

1. **Sales are not harmed.** Non-inferiority: the 95% range for the change in conversion must stay above the limit.
2. **Fewer late orders.** Tested only if the first holds, so the two tests share one 5% error rate.

### Size for late orders

Expected without a change: [[cur.all.late]]. Two-sided 5%, power 80%.

| Smallest effect | Orders per group | Customers per group | Weeks |
|---|---|---|---|
[[xb_table]]

These include two corrections:

- **Several orders per customer.** There are [[xb_opc]] orders per customer. Orders of one customer are alike (correlation [[xb_icc]]), which raises the size by a factor of [[xb_deff]]. Use standard errors grouped by customer.
- **Looking more than once.** Three planned looks raise the size by [[xb_look_factor]].

With 1.5 points, [[xb_n]] orders per group take about [[xb_weeks]] weeks at [[xb_week_n]] orders a week. When historical orders were dealt into two groups of that size, the difference was found [[xb_power]] of the time, because the rule's effect in history is larger than 1.5 points.

### Size for conversion

Olist's conversion is not in the data, so these are examples. This part decides how long the test runs.

| Assumed conversion | Largest accepted fall | Visitors per group |
|---|---|---|
[[xb_conv]]

The simulator shows why the limit matters: with its example costs, a loss of [[rec.money.sales]] of sales cancels the gain. A limit of 5% would let through a loss that costs far more than the rule saves. **With that economics, a test can rule out a disaster, but not prove a profit.** Say so before the start.

### People who buy are not the same in both groups

If longer dates put off impatient buyers, the buyers left in the treated group are different. Late orders per order then compares unlike groups. So:

- Report late orders per eligible visitor too. Everyone assigned is counted there.
- Compare the mix of states, order values and distances between the groups of buyers.
- If the mixes differ, treat the result per order as descriptive.

### When to look and when to stop

- **Follow-up:** the last order is counted 45 days after purchase. An order not delivered by then is late.
- **Looks:** after a third, two thirds and all of the orders. Stop early for benefit only beyond z = [[xb_looks]] (O'Brien-Fleming limits). This keeps false alarms at 5% overall.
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
| Second measure | The same among customers who answer. It was [[xa_base]] for such orders |

### Assigned is not the same as answered

Asking later can change who answers. Then a lower share among those who answer may only mean that unhappy customers stopped answering. So the main result counts every assigned order, and an order without an answer counts as "no low rating". Report the share that answers beside it.

### Size

Olist's file has a review for nearly every order, which is unusual. A real response rate may be much lower, so more orders must be assigned.

| Smallest effect | Answers per group | Assigned if 80% answer | If 60% | If 40% | Months, at 60% |
|---|---|---|---|---|---|
[[xa_table]]

At [[xa_month_n]] such orders a month, a 10-point effect takes about [[xa_months]] months if 60% answer. In 4,000 simulated tests with [[xa_n]] answers per group the effect was found [[xa_power]] of the time, with [[xa_false]] false alarms.

### How far could missing answers mislead?

Suppose those who answer show 10 points fewer low ratings. If everyone who stayed silent was unhappy in one group and happy in the other, the true difference among all orders could be anywhere here:

| Answer rate, control | Answer rate, treated | Difference among answers | Possible difference among all |
|---|---|---|---|
[[xa_bounds]]

With 95% answering the direction is safe. With 60% it is not. So the plan has to include reminders, the same in both groups.

### Same-day cases

If the survey and the parcel share a date, the data does not show which came first. In the past this mattered: the gap is [[gap]], [[gap_same]] or [[gap_none]] stars, depending on how those days are counted. The experiment must store the exact time of both.

## Both experiments

- Write the plan down before the start and report the result either way.
- Assumptions used above: past rates hold, orders of different customers are independent within a week, and assignment works. Check each one in the first week.

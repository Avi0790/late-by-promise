# Memo: delivery promises at Olist

**To:** Director of Operations (a role assumed for this exercise)
**From:** Avinaya Khadka
**Decision needed:** approve a pilot of [[pilot_days]] more days on the promised date, for half of the customers

A two-page version with charts is in [executive-brief.pdf](executive-brief.pdf).

## The short version

Adding [[pilot_days]] days to today's dates would have cut late orders from [[cur.all.late]] to [[rec.all.late]] over eleven months. It is one setting. A model reaches about the same with fewer longer dates, but at our example costs it does not pay for itself. Neither makes a parcel arrive sooner. The open question is whether longer dates cost sales, and only a pilot can answer it.

## What the data shows

| Rule | Days promised | Late, all months | Before 15 Jan 2018 | 15 Jan to 28 Feb 2018 | Mar to Jul 2018 | Effort |
|---|---|---|---|---|---|---|
[[short_table]]

- **The simple rule helps in every period.** Late orders fall by [[rec_vs_cur.all.rel]] (range [[rec_vs_cur.all.rel_ci]]). In the slow weeks from 15 January to 28 February it still leaves [[rec.middle.late]] late.
- **The model is better aimed.** Used only to extend dates, it leaves [[cand.all.same]] of them unchanged and adds [[cand.all.extra]] days on average. Its late rate cannot be told apart from the simple rule.
- **The model alone is a risk.** It also shortens dates. Before March it had [[alone.early.late]] late orders, against [[cur.early.late]] with today's dates.
- **Most delays start after the seller ships.** In [[after_share]] of late orders the handover was on time.

## How sure is the number of days?

| Stage | Result |
|---|---|
| Chosen on 1 March 2018 from what was known then | +[[frozen_days]] days |
| Chosen in hindsight from all eleven months | +[[pilot_days]] days |
| Confirmed on new orders | Pending |

The third day is there because of the bad weeks. Without mid-January to February the same rule picks 2. An alternative is to add 5 days only while a weekly alarm is on: [[temp5.all.late]] late with [[temp5.all.days]] days, and [[alarm.off]] of orders keep today's date. It needs a small table and no model. I found it after seeing the results, so test it after this pilot.

## What it could be worth

These are examples, not measured results. They assume [[bz_orders]] orders a month, BRL [[bz_cost]] for a missed promise, and savings on half of the rescued ones.

| | [[rec.name]] | [[cand.name]] |
|---|---|---|
| Promises rescued in a year | [[rec.money.relabeled]] | [[cand.money.relabeled]] |
| Result in year one | about BRL +[[rec.money.first]] | about BRL -[[cand.money.first]] |
| Pays only if a missed promise costs at least | BRL [[rec.money.even]] | BRL [[cand.money.even]] |

The simple rule stops paying if it loses more than [[rec.money.sales]] of sales, at a margin of BRL [[bz_margin]] per order. That is a small loss, so sales must be measured.

## What I ask you to approve

| Step | Why | Stop if |
|---|---|---|
| Pilot [[pilot_days]] more days on half of the customers | Measures late orders and sales together | Conversion falls below the agreed limit |
| Run the model unseen, only to extend dates | It must beat the simple rule on new orders | It does not after 8 weeks |
| Send the survey after arrival, for half of the late orders | [[sent_share]] of late customers are asked by the day of arrival | Clearly fewer customers answer |
| Contact the [[flagged]] flagged sellers, with a comparison group | They have [[fl_missed]] of missed deadlines | No gain over the group not contacted |

## What could go wrong

- **It is a look back.** The rules were scored on months I had already seen. New orders may behave differently.
- **Bad weeks.** The worst month still had [[rec.all.worst]] late orders. The rule meets the [[target]] target in the best estimate, not with certainty.
- **Old data.** It covers 2017 and 2018. Check today's figures before setting the number of days.

# Data quality report

Shares refer to the group each problem belongs to. "Largest change" is how far the late rate or the low review rates move when the affected orders are removed.

| Problem | Rows | Share | Severity | What was done | Largest change |
|---|---|---|---|---|---|
[[quality_table]]

No result moves by more than about half a point. The largest change comes from orders with several sellers. They arrive late less often ([[multi_late]]) but get more low ratings.

## Who is left out, and what that means

The analysis covers delivered orders. That leaves out:

- **Canceled and unavailable orders.** If some were canceled because they were slow, the true problem is larger than reported.
- **Shipped orders without a delivery date** ([[never]]). Some may be lost parcels, some lost records. With all of them as late, the late rate is [[late_upper]].
- **Orders bought in August 2018 or later.** Recorded deliveries almost stop on 31 August, so slow orders are missing.

The findings describe orders that reached the customer. They do not describe every order.

## Payments

[[pay_ok]] of orders have payments equal to goods plus freight. The other [[pay_off]] are listed in `sql/analyses/08_payment_match.sql`. Payments are not used in any finding.

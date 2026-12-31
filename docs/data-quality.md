# Data quality report

Shares refer to the group each problem belongs to. "Largest change" is how far the late rate or the low review rates move when the affected orders are removed.

| Problem | Rows | Share | Severity | What was done | Largest change |
|---|---|---|---|---|---|
| Recorded deliveries almost stop after 31 August 2018 | 6,351 | 6.60% | High | Orders bought in August are left out of the analysis. Slow ones are missing, so the month looks better than it was. |  |
| Shipped, promise passed, no delivery ever recorded | 1,050 | 1.16% | High | Left out of the main late rate, because no arrival is known. An upper late rate counts them as late. |  |
| Canceled or unavailable orders | 1,091 | 1.18% | Medium | Left out. Results describe delivered orders only. Some may have been canceled because they were slow, and that cannot be seen. |  |
| Orders with several sellers | 1,160 | 1.29% | Medium | Kept. The source has one handover time per order, so no seller is held responsible. Seller results use one-seller orders. | 0.52 points |
| Handed to the carrier before payment was approved | 1,264 | 1.41% | Low | Kept. Approval time is not used in any result or model. | 0.07 points |
| Delivered before it was handed over | 19 | 0.02% | Low | Kept for late rates. Late ones are marked 'cannot be attributed'. | 0.01 points |
| No handover time | 1 | 0.00% | Low | Kept for late rates, left out of handover rates. | 0.01 points |
| Distance unknown (postcode not in the map file) | 451 | 0.50% | Low | Kept. The model accepts missing values. Left out of distance bands. | 0.06 points |
| Product category unknown | 1,328 | 1.48% | Low | Kept under 'unknown'. | 0.09 points |
| No review | 622 | 0.69% | Low | Left out of review results. Late orders lack a review more often. | 0.11 points |
| More than one review for an order | 521 | 0.58% | Low | The first answer is used: it is closest to the delivery. | 0.01 points |
| Orders without items | 775 | 0.78% | Low | Cannot be analyzed. None of them has the status 'delivered'. |  |
| Review score but no survey date | 0 | 0.00% | None | Nothing to do. |  |

No result moves by more than about half a point. The largest change comes from orders with several sellers. They arrive late less often (1.1%) but get more low ratings.

## Who is left out, and what that means

The analysis covers delivered orders. That leaves out:

- **Canceled and unavailable orders.** If some were canceled because they were slow, the true problem is larger than reported.
- **Shipped orders without a delivery date** (1,050). Some may be lost parcels, some lost records. With all of them as late, the late rate is 7.9%.
- **Orders bought in August 2018 or later.** Recorded deliveries almost stop on 31 August, so slow orders are missing.

The findings describe orders that reached the customer. They do not describe every order.

## Payments

99.67% of orders have payments equal to goods plus freight. The other 331 are listed in `sql/analyses/08_payment_match.sql`. Payments are not used in any finding.

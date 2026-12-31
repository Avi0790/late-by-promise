# Business requirements: delivery promises

This is a portfolio exercise. I had no contact with Olist. **The current process is inferred from the data, and the roles and future process are proposals.** No interviews took place.

## Problem and scope

Customers get dates that are too long on average and still too short for [[late]] of orders. In scope: how the date is set, how it is watched, and when the review survey goes out. Out of scope: carrier contracts, prices, warehouse work.

## Who is affected

| Role (assumed) | What they need | Possible conflict |
|---|---|---|
| Customer | A date that holds | Prefers short dates |
| Operations director | Fewer late orders, no surprises | Pays for support and tools |
| Sales lead | No loss of orders | Longer dates may cost sales |
| Seller manager | A fair and short list of sellers | Sellers may dispute it |
| Sellers | Clear deadlines | Are not to blame for delays on the road |
| Support team | Fewer complaints | Needs a warning in bad weeks |

## Process

**Today, as far as the data shows**

1. The customer orders and gets a date.
2. Payment is approved. The seller has a shipping limit.
3. The seller hands the parcel to the carrier.
4. The parcel arrives, or the date passes.
5. A survey goes out about [[sent_days]] days after the promised date, or after delivery if that is earlier.
6. In May and June 2018 dates were raised sharply for about three weeks, so somebody can change them quickly.

**Proposed**

1. The model sets the date from data known at checkout.
2. If the model fails, the table by state sets it.
3. Every Monday the monitor reports. A person decides whether to add days.
4. The survey goes out after delivery. If the parcel is late, a message about the delay goes out in its place.
5. Every month the model learns again and must pass the release checks.

## Business requirements

| ID | Requirement | Why | Measured by |
|---|---|---|---|
| B1 | At most [[target]] of orders arrive late over a quarter | Olist's own level before the test | Late rate |
| B2 | The average promise grows by no more than an agreed number of days | Protects sales | Days promised |
| B3 | No large state gets worse | A national average can hide harm | Late rate by state |
| B4 | A bad period is noticed within two weeks | March 2018 lasted for weeks | Monitor |
| B5 | Reviews measure the product, not the wait | [[sent_share]] of late customers were asked by the day of arrival | Share of surveys sent before arrival |

## Functional requirements

| ID | The system must | Serves | Accepted when |
|---|---|---|---|
| F1 | Return a whole number of days for every order | B1 | No empty answers in a week of orders |
| F2 | Use only data known at checkout | B1 | The feature list matches the methodology |
| F3 | Fall back to the table by state if an input or the model is missing | B1 | A forced failure still gives a date |
| F4 | Store the date, the model version and the inputs | B1, B3 | Any past date can be explained |
| F5 | Refuse a new model that makes a state with 300 or more orders worse | B3 | The release test fails on such a model |
| F6 | Send the weekly monitor report | B4 | It arrives every Monday |
| F7 | Let an authorized person add days, with a reason and an end date | B4 | The change is logged and ends by itself |
| F8 | Hold the survey until delivery is confirmed | B5 | No survey before arrival in the treated group |

## Business rules

- **Late:** the parcel arrives on a day after the promised date. The promised day itself is on time.
- **Missed deadline:** the carrier got the parcel after the shipping limit. Not used for orders with several sellers.
- **Promises are never shortened** after the customer has seen them.
- **A flag on a seller starts a conversation.** It must not trigger a penalty.

## KPIs

| KPI | Definition | Source | Watch out for |
|---|---|---|---|
| Late rate | Late orders / delivered orders | `mart.delivery.is_late` | Orders never delivered are missing |
| Upper late rate | Same, with overdue undelivered orders as late | `mart.never_recorded` | May include lost records |
| Days promised | Promised date minus purchase date | `promised_days` | Easy to improve by getting late more often |
| Severe delay | Over 7 days late / delivered | `days_late` | |
| Missed deadline rate | Late handovers / one-seller orders | `mart.seller_order` | Small sellers swing by chance |
| Low review rate | 1 or 2 stars / reviews | `score` | Depends on survey timing |
| Pinball loss | Cost of a promise at the target | `results/policy.json` | Compare on the same orders only |

## Risks

| Risk | Likelihood | Impact | Response |
|---|---|---|---|
| Longer dates reduce sales | Unknown | High | Experiment with a sales limit before rollout |
| A new disruption is not foreseen | High | High | Monitor, and a person who may add days |
| Delivery habits changed since 2018 | High | High | Run unseen on current orders first |
| Sellers feel blamed | Medium | Medium | Show the evidence, ask for reasons |
| The model gets worse over time | Medium | Medium | Monthly release checks |

## User acceptance tests (planned, not carried out)

| Test | Steps | Expected |
|---|---|---|
| Date at checkout | Order for a customer in Bahia from a seller in São Paulo | A whole number of days, saved with its version |
| Missing weight | Same, without product weight | Still a date |
| Model switched off | Turn the model off and order | Date from the table by state |
| Manual extension | Add 5 days for one week | New orders get it, old ones do not, it ends by itself |
| Survey | Mark an order late, then delivered | Survey only after delivery |

## Going live

1. **Unseen, 8 weeks.** Compare with real dates on new orders. Go on if the late rate is at or below Olist's own.
2. **Experiment.** See the [experiment plan](experiment-plan.md).
3. **Step by step:** 10%, 50%, all, with two weeks between steps.
4. **Watch weekly:** late rate, days promised, sales, monitor. **Monthly:** states, sellers, model checks.
5. **Go back** to the old dates if the late rate is above the old level for two weeks. Keep the old rule running for that.

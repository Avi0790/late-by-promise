# Analytical audit

Every finding was checked again in two rounds. Nothing was kept only because it had been written down.

## Round two: the model against simple rules

### A. The model was better in five months and worse before. Severity: high

- **Affected:** "Late orders fall from 7.2% to 4.8%", the memo, the simulator.
- **Problem:** the result covered March to July 2018 only. The methodology had a table for the months before, and in it the model did worse than Olist. The text did not say so.
- **Business impact:** a rollout before a busy season could have raised late orders. Before 15 January 2018 the model alone had [[alone.early.late]] late against [[cur.early.late]].
- **Correction:** every rule is now scored on all eleven months. The periods are shown side by side.
- **Evidence:** over [[all.weeks]] weeks the model alone has [[alone.all.late]] late and Olist [[cur.all.late]].

### A2. The number of added days leans on a few weeks. Severity: medium

- **Raised by:** an outside review of version 3.
- **Problem:** the memo compared the early and late months and left out 15 January to 28 February 2018. The choice of [[pilot_days]] days depends on those weeks. The code also took the largest number of days if none reached the target.
- **Correction:** the period is in every table, the choice is repeated with periods left out, and a failed choice stops the build with a reason.
- **Evidence:** without those weeks the rule chooses 2. An alarm that adds days only in bad weeks does about as well and is the next option to test.

### B. The obvious alternative was missing. Severity: high

- **Affected:** "The model beats every simple rule."
- **Problem:** nobody had asked what happens if Olist just adds a few days.
- **Correction:** 1, 2, 3 and 5 added days, and days by state, are scored on the same orders.
- **Evidence:** [[rec.name]] has [[rec.all.late]] late. The model used only to extend dates has [[cand.all.late]]. The difference could be chance.

### C. The project recommended two different models. Severity: medium

- **Problem:** the text recommended the checkout-safe model. The memo, the simulator and the page used version 1.
- **Correction:** `src/registry.py` names one rule per role, and texts refer to roles. A test reads the documents.

### D. A kept promise was treated like a saving. Severity: medium

- **Problem:** the simulator counted money for every order that moved from late to on time, although the parcel arrives on the same day.
- **Correction:** only a share saves money. The default is half, and it is an assumption.

### E. The model could shorten dates in a risky way. Severity: medium

- **Problem:** it learns from calm weeks and becomes too optimistic.
- **Correction:** the candidate may only extend a date, by at most [[cap]] days. It then cannot make any state worse.
- **Caution:** I thought of this rule after seeing the results. It needs new orders.

### F. The experiment plan compared buyers only. Severity: medium

- **Problem:** if longer dates put buyers off, the buyers in the two groups differ. Reviews had the same problem with answers.
- **Correction:** everyone who saw a date, or every order assigned, is counted.

## Round one: version 1

### Problems that changed a conclusion

#### 1. The headline used knowledge of the future. Severity: high

- **Affected:** "A model could promise 1.9 fewer days at the same late rate."
- **Problem:** the saving was read from a curve at Olist's late rate in the test period. Nobody knows that rate in advance. The setting shown by month was also picked with test data.
- **Business impact:** a manager could have shortened dates and got more late orders.
- **Correction:** `src/policy.py` fixes the target, the rules and every setting on 1 March 2018 and then scores later orders. The old view stays, labelled as hindsight.
- **Evidence:** tests replace all later outcomes and get the same settings. Round two then changed the answer again.

#### 2. The last month was incomplete. Severity: high

- **Affected:** late rate, model test, all averages.
- **Problem:** recorded deliveries almost stop after 31 August 2018. Slow orders bought in August are missing, so that month looks fast ([[aug_n]] orders, [[aug_late]] late).
- **Correction:** the analysis ends with orders bought in July.
- **Evidence:** `test_deliveries_really_stop_after_august`. Daily deliveries fall from hundreds to a handful.

#### 3. The regional table was built on the wrong test. Severity: medium

- **Affected:** regional results.
- **Problem:** the earlier table used the setting picked on test data and included August.
- **Correction:** states are scored with fixed rules.
- **Evidence:** from March to July the model alone did better there. Over all eleven months it did worse: [[alone.MG.after]] late against [[alone.MG.before]]. Used only to extend, it has [[cand.MG.after]]. So version 1 was right to worry, for the wrong reason.

#### 4. "The data cannot say" was too strict on repeat purchase. Severity: medium

- **Affected:** customer retention.
- **Problem:** canceled later orders counted as a return, and orders from 2016 were ignored when finding a first purchase. Only one definition was tried.
- **Correction:** clear definitions, four variations and a survival model that uses every customer.
- **Evidence:** all six results point the same way ([[sens_lo]] to [[sens_hi]] for the variations, hazard ratio [[hr]], range [[hr_lo]] to [[hr_hi]]). Only the last one excludes no effect, so the text says "seems", not "does".

### Problems that did not change a conclusion

| Problem | Severity | Correction | Effect |
|---|---|---|---|
| Orders with several sellers were given to one of them by ID | Medium | A table with one row per seller and order. No seller is named when there are several | [[multi]] orders. Seller results hardly move |
| Quantiles could cross: a 95% date before a 90% date | Medium | Dates are sorted. The fixed rules use one quantile only | [[cross]] of orders affected before the repair, by up to [[cross_max]] days |
| Orders still under way were dropped from training | Medium | They enter at their present age | Removes a tilt toward fast orders |
| Reading a curve outside its range repeated the end point | Low | It now returns nothing, and the page says "not measured" | None in the published numbers |
| The shipping limit may contain part of Olist's promise | Medium | A checkout-safe model without it | [[alone.all.late]] late against [[v1.all.late]] |
| `NaN` in `findings.json` | Low | Strict JSON. A test reads every file with a strict parser | Files now open in any tool |
| Orders shipped and never delivered were not mentioned | Medium | Counted and shown as an upper late rate | [[late]] to [[late_upper]] |
| "The seller missed the limit" sounded like blame | Medium | Three patterns: late handover, late after timely handover, cannot be attributed | In only [[covers]] of late handovers was the overrun long enough to explain the delay |
| Same-day surveys were counted as "before arrival" | Low | All three treatments are reported | Gap of [[gap]], [[gap_same]] or [[gap_none]] stars |

### Checked and found sound

- Items are summed before joining, so no order is counted twice.
- Recent speed of sellers and routes uses past deliveries only.
- The first review is kept for orders with several.
- Seller rates are adjusted for small numbers, and the adjustment recovers a known answer in a test.

## What remains open

- **No untouched test exists.** I have seen every month in this data. New orders are needed.
- **[[all.weeks]] weeks, one Black Friday.** Ranges built from whole weeks are honest about that, but they cannot add information.
- **Lost parcels.** The test covers delivered orders. A parcel that never arrives is late under every rule, so it would raise all late rates by the same amount.
- **Unseen causes.** Weather, carrier choice and stock are not in the data.

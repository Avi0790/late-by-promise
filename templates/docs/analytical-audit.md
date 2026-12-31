# Analytical audit of version 1

Every finding of version 1 was checked again. Nothing was kept only because it had been written down. Severity says how far a problem could mislead a decision.

## Problems that changed a conclusion

### 1. The headline used knowledge of the future. Severity: high

- **Affected:** "A model could promise 1.9 fewer days at the same late rate."
- **Problem:** the saving was read from a curve at Olist's late rate in the test period. Nobody knows that rate in advance. The setting shown by month was also picked with test data.
- **Business impact:** a manager could have shortened dates and got more late orders.
- **Correction:** `src/policy.py` fixes the target, the rules and every setting on 1 March 2018 and then scores later orders. The old view stays, labelled as hindsight.
- **Evidence:** with fixed rules the model promises [[v_more]] **more** days and has [[v_fewer]] points fewer late orders. Tests replace all later outcomes and get the same settings.

### 2. The last month was incomplete. Severity: high

- **Affected:** late rate, model test, all averages.
- **Problem:** recorded deliveries almost stop after 31 August 2018. Slow orders bought in August are missing, so that month looks fast ([[aug_n]] orders, [[aug_late]] late).
- **Correction:** the analysis ends with orders bought in July.
- **Evidence:** `test_deliveries_really_stop_after_august`. Daily deliveries fall from hundreds to a handful.

### 3. Minas Gerais was not made worse. Severity: medium

- **Affected:** regional results.
- **Problem:** the earlier table used the setting picked on test data and included August.
- **Correction:** states are scored with fixed rules.
- **Evidence:** Minas Gerais has [[mg_v]] late with the model and [[mg_o]] with Olist's dates. [[states_worse]] of [[states_n]] large states do worse. A test now fails if one does.

### 4. "The data cannot say" was too strict on repeat purchase. Severity: medium

- **Affected:** customer retention.
- **Problem:** canceled later orders counted as a return, and orders from 2016 were ignored when finding a first purchase. Only one definition was tried.
- **Correction:** clear definitions, four variations and a survival model that uses every customer.
- **Evidence:** all six results point the same way ([[sens_lo]] to [[sens_hi]] for the variations, hazard ratio [[hr]], range [[hr_lo]] to [[hr_hi]]). Only the last one excludes no effect, so the text says "seems", not "does".

## Problems that did not change a conclusion

| Problem | Severity | Correction | Effect |
|---|---|---|---|
| Orders with several sellers were given to one of them by ID | Medium | A table with one row per seller and order. No seller is named when there are several | [[multi]] orders. Seller results hardly move |
| Quantiles could cross: a 95% date before a 90% date | Medium | Dates are sorted. The fixed rules use one quantile only | [[cross]] of orders affected before the repair, by up to [[cross_max]] days |
| Orders still under way were dropped from training | Medium | They enter at their present age | Removes a tilt toward fast orders |
| Reading a curve outside its range repeated the end point | Low | It now returns nothing, and the page says "not measured" | None in the published numbers |
| The shipping limit may contain part of Olist's promise | Medium | A checkout-safe model without it | [[safe_late]] late against [[v_late]] |
| `NaN` in `findings.json` | Low | Strict JSON. A test reads every file with a strict parser | Files now open in any tool |
| Orders shipped and never delivered were not mentioned | Medium | Counted and shown as an upper late rate | [[late]] to [[late_upper]] |
| "The seller missed the limit" sounded like blame | Medium | Three patterns: late handover, late after timely handover, cannot be attributed | In only [[covers]] of late handovers was the overrun long enough to explain the delay |
| Same-day surveys were counted as "before arrival" | Low | All three treatments are reported | Gap of [[gap]], [[gap_same]] or [[gap_none]] stars |

## Checked and found sound

- Items are summed before joining, so no order is counted twice.
- Recent speed of sellers and routes uses past deliveries only.
- The first review is kept for orders with several.
- Seller rates are adjusted for small numbers, and the adjustment recovers a known answer in a test.

## What remains open

- **The final test is not untouched.** I saw these months in version 1, and I drew up the second guarded design after the first one failed. Its settings use earlier data only, but new orders are needed for a clean test.
- **Five months contain about 22 weeks.** Ranges built from whole weeks are honest about that, but they rest on few weeks.
- **Lost parcels.** The test covers delivered orders. A parcel that never arrives is late under every rule, so it would raise all late rates by the same amount.
- **Unseen causes.** Weather, carrier choice and stock are not in the data.

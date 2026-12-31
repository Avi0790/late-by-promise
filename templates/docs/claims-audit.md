# Claims audit

Every main statement in the README, the page, the memo and the other documents, and what stands behind it.

**Kinds of evidence**

- **Observed:** counted directly in the data
- **Estimated:** from a statistical method, with a range
- **Look back:** what a rule would have done with past orders
- **Assumption:** money or cost typed in by the user
- **Proposal:** something to try
- **Not shown:** a cause or effect the data cannot confirm

| Statement | Kind | Support | Wording to avoid |
|---|---|---|---|
| [[late]] of delivered orders came late | Observed | Every order counted, checked twice | "of all orders": undelivered ones are left out |
| [[rec.name]] gives [[rec.all.late]] late | Look back | [[all.weeks]] weeks, range [[rec.all.late_ci]] | "will reduce" |
| The rule meets the [[target]] target | Look back | Best estimate yes, [[rec.all.sure]] of redraws | "guarantees" |
| Three added days is the right number | Look back | Chosen with all months known. Before that the rule chose [[frozen_days]]. Without the slow weeks it chooses 2 | "proven", "optimal" |
| Adding days only in bad weeks does as well | Look back | [[temp5.all.late]] late against [[rec.all.late]]. Thought of after seeing the data | "better" |
| The model equals the simple rule on late orders | Look back | Range [[cand_vs_rec.all.late_ci]] points includes zero | "is as good": a small difference may exist |
| The model is better aimed | Look back | Pinball [[cand_vs_rec.all.pin]], range [[cand_vs_rec.all.pin_ci]] | "is better for the business" |
| The model alone made service worse | Look back | [[alone.all.late]] against [[cur.all.late]]. The range for the difference, [[alone_vs_cur.all.late_ci]] points, includes zero over all months. Before 15 January it does not | "always fails" |
| Parcels arrive faster with a new rule | **False** | Arrival dates do not change | Any wording about speed |
| Rescued promises save money | Assumption | Half of them, by default. No cost data | "saves", "ROI" without "example" |
| The simple rule pays in year one, the model does not | Assumption | Example costs only | "is profitable" |
| Longer dates may cost sales | Not shown | No visitors in the data | "customers accept longer dates" |
| Sellers handed over in time in [[after_share]] of late orders | Observed | One-seller orders with a handover time | "the carrier is to blame": no carrier is named |
| [[flagged]] sellers miss deadlines often | Estimated | 95% certainty, checked on later months | "bad sellers" |
| The postal strike caused March 2018 | Not shown | Timing fits, but the rise began a week earlier | "because of the strike" |
| Early surveys go with lower ratings | Estimated | [[gap]] stars, range [[gap_lo]] to [[gap_hi]], same delay, state and month | "the survey causes" |
| Late customers come back less | Estimated | Odds ratio [[rep_or]], range [[rep_lo]] to [[rep_hi]] includes no effect. Survival model [[hr]], range [[hr_lo]] to [[hr_hi]] | "lose customers" |
| Send the survey after arrival | Proposal | Needs Experiment B | "will improve scores" |
| The model is ready to use | **Not claimed** | It has never run on live orders | "production-ready" |

## Corrected in this review

| Before | Problem | Now |
|---|---|---|
| "A model fixed in advance cuts late orders by 34%" | True for five months. Eleven months point the other way for the model alone | Replaced by the comparison over all months |
| "The model beats every simple rule" | Nobody had compared it with adding a few days | Added-day rules are in every table |
| "Untouched" or "final" test | The months had been seen before | "Look back" |
| The memo and simulator used version 1, the text recommended another model | Two recommendations in one project | One register of rules, checked by a test |
| Every avoided late order saved money | The parcel still arrives on the same day | Only a share does, and you set it |
| "Sellers cause missed deadlines" | A record shows when, not why | "have missed deadlines" |
| "In Minas Gerais the model does better" | Only from March to July | By state over all months |

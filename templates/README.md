# Late by promise

**An online marketplace promised delivery in [[promised0]] days, delivered in [[actual0]], and was still late for 1 order in [[one_in]]. What should it promise?**

By Avinaya Khadka | SQL, PostgreSQL, Python, scikit-learn, statsmodels, JavaScript

**The answer in 30 seconds**

- **Do the simple thing first.** Adding [[pilot_days]] days to today's dates would have cut late orders from [[cur.all.late]] to [[rec.all.late]] on [[all.orders]] real orders.
- **That number is a pilot setting, not a proven one.** The rule picked [[frozen_days]] days before the later months were known and picks [[pilot_days]] with all of them. New orders still have to confirm it.
- **The machine learning model did not earn its place yet.** It needs fewer longer dates for the same result, but at example costs it does not pay for itself. Used alone it made things worse in [[alone.all.states_worse]] of [[alone.all.states_n]] states.
- **A later date is not a faster parcel.** The gain is a kept promise. Whether longer dates cost sales needs a pilot.

**[Open the live page](https://avi0790.github.io/late-by-promise/)**. Or read the [two-page brief](docs/executive-brief.pdf) or the [decision memo](docs/executive-memo.md). The page also works offline: download the repository and open `site/index.html`.

![Average days promised against late orders for each rule](docs/images/rules.png)

## Main findings

| Question | Answer |
|---|---|
| Which rule should be tried? | [[rec.name]]: [[rec.all.late]] late, [[rec_vs_cur.all.late]] points fewer (95% range [[rec_vs_cur.all.late_ci]]) |
| Is the model better? | On days for the same reliability, yes. On late orders, no clear difference |
| What happened in March 2018? | Parcels spent [[tr_slow]] days on the road in place of [[tr_before]], while promises got shorter. Late orders rose from [[sl_before]] to [[sl_slow]] |
| Where is the time lost? | In [[after_share]] of late orders the seller had handed over in time |
| Which sellers need attention? | [[flagged]] of [[sellers]] have [[fl_missed]] of the missed deadlines |
| What do late orders do to reviews? | [[low_late]] get 1 or 2 stars, against [[low_ok]] of the others. The survey often goes out before the parcel arrives |
| Do late customers stay away? | It looks that way, but the evidence is thin |

## What I would recommend

1. **Pilot [[pilot_days]] more days** on half of the customers, and measure sales as well as late orders.
2. **Test a temporary version next:** 5 more days only while a weekly alarm is on.
3. **Run the model unseen,** only to extend dates. It has to beat the simple rule on new orders.
4. **Send the review survey after the parcel arrives,** first for half of the late orders.
5. **Contact the flagged sellers, and keep a comparison group.**

## The rules compared

[[all.orders]] orders, September 2017 to July 2018. Each month is scored using only what was known on its first day.

| Rule | Days promised | Added | Late | 95% range | Over 7 days late | Pinball loss | Worst month | Effort |
|---|---|---|---|---|---|---|---|---|
[[rule_table_all]]

- **Simple rules win early, the model wins late.** Before 15 January 2018 the model alone had [[alone.early.late]] late orders against [[cur.early.late]]. From March it had [[alone.final.late]] against [[cur.final.late]].
- **Used only to extend dates,** the model is safe in both periods. It has the better pinball loss, one score for days and lateness.
- **[[all.weeks]] weeks is not many.** The recommended rule meets the [[target]] target in the best estimate, and in [[rec.all.sure]] of redrawn histories.

## Where the three days come from

| Stage | What was known | Result |
|---|---|---|
| Chosen on 1 March 2018 | Orders bought before 15 January 2018 | +[[frozen_days]] days |
| Chosen in hindsight, for the pilot | All eleven months | +[[pilot_days]] days |
| Confirmed on new orders | Nothing yet | Pending |

The rule is always the same: the fewest added days that bring late orders to [[target]]. The third day comes from the bad weeks:

| Orders bought | Orders | Late today | +1 | +2 | +3 | +5 | Rule picks |
|---|---|---|---|---|---|---|---|
[[choice_table]]

**So does Olist need it all year?** Perhaps not. Adding 5 days only while a simple weekly alarm is on gives [[temp5.all.late]] late with [[temp5.all.days]] days, against [[rec.all.late]] with [[rec.all.days]]. The alarm compares parcels with the usual time in each state and needs no model. I thought of this after seeing the results, so it is the next option to test.

## How the conclusion changed

| Version | Claim | Why it was replaced |
|---|---|---|
| 1 | A model saves 1.9 days | It used a late rate nobody could know in advance |
| 2 | A model cuts late orders by a third | True for March to July 2018 only. The months before point the other way |
| 3 | Add [[pilot_days]] days, keep the model unseen | Scored on all eleven months, against simple rules |

I kept the history because it shows the work. The [audit](docs/analytical-audit.md) has the details.

## The interactive page

| View | What you can do |
|---|---|
| The story | Read the findings and switch between periods |
| Decide | Set your limits and see which rules pass, and why the others do not |
| Explore orders | Filter by month, customer state and seller state. Download the table |
| Sellers | Sort, search and open a seller's history |
| Business simulator | Enter your own costs and see where the case turns |
| Method and checks | See the test design, the data problems and the definitions |

![Decision view](docs/images/decide.png)

![Explore view](docs/images/explore.png)

## How it works

```mermaid
flowchart LR
  A[Olist CSV files] --> B[(PostgreSQL: raw, clean)]
  B --> C[(mart: one row per order, one per seller and order)]
  C --> D[SQL analyses]
  C --> E[Promise rules, scored month by month]
  C --> F[Slowdown, regions, sellers, reviews]
  R[registry.py: rules and roles] --> E
  R --> H
  D & E & F --> G[results/*.json]
  G --> H[Page, README, documents, PDF]
```

Every number in this file, the page and the documents comes from `results/`. Texts refer to a rule by its role, so the recommendation is set in one place.

| Path | What it is |
|---|---|
| `sql/` | Cleaning, the main tables, and ten analyses that each state their question and limit |
| `src/registry.py` | All rules, their roles and cost assumptions |
| `src/policy.py` | Scores every rule, with paired tests, transitions and regions |
| `src/decision.py`, `src/business.py` | The logic of the decision view and the simulator |
| `src/operations.py`, `src/customers.py` | March 2018, sellers, reviews, repeat purchase |
| `src/experiments.py`, `src/quality.py` | Sample sizes and the data report |
| `src/promise_model.py` | The view in hindsight |
| `src/build.py`, `src/brief.py` | Page, documents and PDF |

## Documents

- [Executive brief, 2 pages](docs/executive-brief.pdf) and [decision memo](docs/executive-memo.md)
- [Analytical audit](docs/analytical-audit.md): what was wrong and how it was fixed
- [Claims audit](docs/claims-audit.md): how well each statement is supported
- [Methodology](docs/methodology.md): rules, periods, features and uncertainty
- [Business requirements](docs/business-requirements.md), [experiment plan](docs/experiment-plan.md), [data quality](docs/data-quality.md)
- [Progress and test record](docs/progress.md), [user test](docs/user-test.md) (ready, not carried out)

## Run it yourself

You need Python 3.12 or newer, Git, Make and PostgreSQL (built and tested on version 16).

```bash
git clone https://github.com/Avi0790/late-by-promise.git
cd late-by-promise
pip install -r requirements.txt
playwright install chromium      # for the PDF and the page tests

createdb olist
export OLIST_DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/olist

make all     # download, analyze, build: about 10 minutes
make test
```

## How it is checked

- The main results, the added-day rules and the late-to-on-time counts are calculated again with pandas from the CSV files.
- Tests replace future outcomes with nonsense and check that settings and forecasts stay the same.
- Tests stop a document from recommending another rule than the registry does.
- Browser tests run at three screen sizes, compare filters with the database, and compare the decision view and simulator with the Python code. An accessibility scan covers every view.
- GitHub rebuilds everything from the downloaded data and checks that the committed files still match.

## Limits

- **A look back, not an untouched test.** I had seen these months before. Only new orders can confirm the results.
- Delivered orders only. [[never]] more were shipped without a delivery date. Counted as late, they raise the overall late rate from [[late]] to [[late_upper]].
- August 2018 is left out, because recorded deliveries almost stop after it.
- No costs, margins, carrier names or visitors who did not buy.
- Links are adjusted for what is recorded. They are not proof of cause.
- Nothing here has run in production, and no experiment has been carried out.

## Data and license

Data: [Olist](https://github.com/olist/work-at-olist-data), MIT License, Copyright (c) 2019 Olist (see `DATA-LICENSE.txt`). State outlines: Natural Earth, public domain. Code: MIT License. Not affiliated with Olist.

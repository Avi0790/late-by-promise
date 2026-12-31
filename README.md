# Late by promise

**Why do online orders arrive late, and what would a better delivery promise really achieve?**

By Avinaya Khadka | SQL, PostgreSQL, Python, scikit-learn, statsmodels, JavaScript

![Orders by days before or after the promised date](docs/images/arrival.png)

Olist, a marketplace in Brazil, promised its customers 24.9 days on average and delivered in 12.8. Even so, 6.8% of 89,852 real orders came late. This project looks for the reasons, tests better promises, and says plainly where the data stops.

**See it:** download the repository and open `site/index.html`. It is one interactive page that works offline.

## What I found

| Question | Answer |
|---|---|
| Can a model set better dates? | Yes, but not shorter ones. With rules fixed in advance, late orders fall from 7.2% to 4.8%, and the average promise grows by 1.6 days |
| What happened in March 2018? | Parcels spent 13.3 days on the road in place of 10.7, just as promises became shorter. Late orders rose from 5.6% to 18.6% |
| Where is the time lost? | In 74% of late orders the seller had handed over in time |
| Which sellers need attention? | 102 of 2,774 have 33% of the missed deadlines |
| What do delays do to reviews? | 64% of late orders get 1 or 2 stars, against 9%. Part of that comes from asking before the parcel arrives |
| Do late customers stay away? | It looks that way, but the evidence is thin |

## What I would recommend

1. **Do not promise shorter dates yet.** The evidence supports fewer late orders, not faster promises.
2. **Run the model beside the current dates, then test it.** Longer dates may cost sales, and this data cannot show that.
3. **Send the review survey after the parcel arrives.** Try it on half of the late orders first.
4. **Use the weekly monitor to warn the delivery team,** not to change dates by itself.
5. **Contact the flagged sellers, and keep a comparison group.** Many would improve anyway.

The [executive memo](docs/executive-memo.md) has this on one page.

## The main result, and why it changed

![Average days promised against late orders for each rule](docs/images/rules.png)

Version 1 of this project said a model could promise about 1.9 fewer days. That number was read from a curve, using a late rate that nobody knew in advance. I kept it as a view in hindsight (1.7 days after corrections, range 0.7 to 2.9) and asked a harder question: **what would a rule have done if it had been fixed before the test?**

Settings were chosen from outcomes known on 1 March 2018 and scored on 32,802 orders from March to July 2018. The target was at most 6% late, the rate Olist had managed until then.

| Rule | Days promised | Late | 95% range | Pinball loss | Over 7 days late | Days late when late | Worst month |
|---|---|---|---|---|---|---|---|
| Olist's dates | 23.8 | 7.2% | 4.6 to 10.3% | 1.42 | 3.2% | 9.5 | 19.0% (2018-03) |
| One number for everyone | 31.3 | 4.3% | 2.3 to 6.7% | 1.65 | 2.1% | 10.8 | 13.7% (2018-03) |
| Quantile by customer state | 28.2 | 4.3% | 2.5 to 6.7% | 1.39 | 1.7% | 8.9 | 13.8% (2018-03) |
| Quantile by route | 27.7 | 4.4% | 2.6 to 6.6% | 1.36 | 1.7% | 8.9 | 13.4% (2018-03) |
| Version 1 model | 25.4 | 4.8% | 2.7 to 7.4% | 1.26 | 2.0% | 9.1 | 15.5% (2018-03) |
| First guarded design (failed) | 33.7 | 1.6% | 1.0 to 2.3% | 1.49 | 0.7% | 10.3 | 4.4% (2018-03) |
| Second guarded design | 28.6 | 2.4% | 1.8 to 3.0% | 1.25 | 0.9% | 9.5 | 4.5% (2018-03) |
| Checkout-safe model, no correction | 25.5 | 4.7% | 2.8 to 7.2% | 1.28 | 2.0% | 9.3 | 14.7% (2018-03) |
| State quantile with the same monitor | 31.4 | 2.0% | 1.5 to 2.5% | 1.38 | 0.8% | 9.7 | 3.7% (2018-03) |

- **The model beats every simple rule on pinball loss,** one score for days promised and days late. The 95% range of the difference stays below zero for each. A table by state reaches 4.3% late but needs 28.2 days.
- **Leaving out the seller's shipping limit costs almost nothing.** That limit may be set together with Olist's own promise, so I recommend the checkout-safe version.
- **My first guarded design failed.** It promised 33.7 days. I kept it in the table.
- **The safeguard is not proven.** It cut March from 14.7% to 4.5% late. Over all five months the gain could be chance (pinball change -0.03, range -0.14 to +0.07).

The second design and version 1 were both made with some knowledge of these months. Read the scores as strong hints, and confirm them on new orders.

## March 2018

Sellers were not slower. If parcels had moved as in January, 11.0% would have been late. If promises had stayed as long, 13.0%. The real figure was 18.6%.

A national postal strike began on 12 March 2018 ([Agência Brasil](https://agenciabrasil.ebc.com.br/geral/noticia/2018-03/saiba-o-que-fazer-para-ficar-com-contas-em-dia-durante-greve-dos-correios)). Orders due in the four weeks from that day were late 20.6% of the time, against 6.9% before. The timing fits, but the rise began a week earlier and the data does not name the carrier. It is context, not a proven cause.

## The interactive page

| View | What you can do |
|---|---|
| The story | Read the findings, move the trade-off slider, open states on the map |
| Explore orders | Filter by month, customer state and seller state. Every number follows. Download the table |
| Sellers | Sort, search and open a seller's history |
| Business simulator | Enter your own costs. The data has none, so every amount is an assumption |
| Method and checks | See the test design, the data problems and the definitions |

![Explore view](docs/images/explore.png)

## How it works

```mermaid
flowchart LR
  A[Olist CSV files] --> B[(PostgreSQL: raw, clean)]
  B --> C[(mart: one row per order, one per seller and order)]
  C --> D[SQL analyses]
  C --> E[Promise rules and backtest]
  C --> F[Slowdown, regions, sellers, reviews]
  D & E & F --> G[results/*.json]
  G --> H[Page, README and documents]
```

Every number in this file, the page and the documents is filled in from `results/`. A test fails if they differ.

| Path | What it is |
|---|---|
| `sql/` | Cleaning, the two main tables, and ten analyses that each state their question and limit |
| `src/policy.py` | Rules fixed in advance: features, calibration, monitor, final test |
| `src/promise_model.py` | The trade-off in hindsight |
| `src/operations.py`, `src/customers.py` | March 2018, regions, sellers, reviews, repeat purchase |
| `src/experiments.py`, `src/business.py` | Sample sizes and the scenario formulas |
| `src/quality.py`, `src/cube.py`, `src/build.py` | Data report, data for the filters, page and documents |
| `config/policy.json` | The frozen settings |

## Documents

- [Executive memo](docs/executive-memo.md): the decision on one page
- [Analytical audit](docs/analytical-audit.md): what was wrong in version 1 and how it was fixed
- [Methodology](docs/methodology.md): periods, features, measures and assumptions
- [Business requirements](docs/business-requirements.md): process, requirements, KPIs, risks, acceptance tests
- [Experiment plan](docs/experiment-plan.md): two proposed experiments with sample sizes
- [Data quality](docs/data-quality.md): every known problem and its effect
- [Progress and test record](docs/progress.md): what was run, and what was not

## Run it yourself

You need Python 3.12 or newer, Git, Make and PostgreSQL (built and tested on version 16).

```bash
git clone https://github.com/Avi0790/late-by-promise.git
cd late-by-promise
pip install -r requirements.txt
playwright install chromium      # only for the page tests

createdb olist
export OLIST_DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/olist

make all     # download, analyze, build: about 5 minutes
make test
```

Without Make, run the commands listed in the `Makefile` in order.

## How it is checked

- The main results are calculated again with pandas from the CSV files, without the project's SQL.
- Tests replace every future outcome with nonsense and check that settings, target and forecasts stay the same.
- Join tests check that no order is lost, doubled or given to the wrong seller.
- Browser tests run at three screen sizes and compare filter results with the database, and the simulator with the Python formulas.
- GitHub rebuilds everything from the downloaded data, tests it, and checks that the committed page still matches.

## Limits

- Delivered orders only, January 2017 to July 2018. August is left out: recorded deliveries almost stop on 31 August, so slow orders are missing.
- 1,050 orders were shipped and never got a delivery date. Counted as late, they raise the late rate to 7.9%.
- No costs, margins, carrier names or visitors who did not buy.
- Links are adjusted for what is recorded. They are not proof of cause.
- Nothing here has run in production, and no experiment has been carried out.

## Data and license

Data: [Olist](https://github.com/olist/work-at-olist-data), MIT License, Copyright (c) 2019 Olist (see `DATA-LICENSE.txt`). State outlines: Natural Earth, public domain. Code: MIT License. Not affiliated with Olist.

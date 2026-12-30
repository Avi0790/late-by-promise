# Late by promise

**Why do online orders arrive late, and can a shop promise a better delivery date?**

By Avinaya Khadka | Python, SQL, PostgreSQL, scikit-learn, statsmodels

![Orders by days before or after the promised date](docs/images/arrival.png)

## The project in one minute

Olist is a marketplace in Brazil where small sellers sell online. Every customer gets a promised delivery date. Olist promised [[promised]] days on average and delivered in [[actual]], yet [[late]] of orders still came late.

So the dates were too cautious for most customers and too short for some. I used [[orders]] real orders to answer five questions:

| Question | Short answer |
|---|---|
| 1. Can a better date be promised? | Yes. My model promises [[saved]] fewer days with the same share of late orders |
| 2. Who causes the delays? | Mostly the time after the seller has shipped ([[carrier_share]] of late orders) |
| 3. Which sellers are a problem? | [[flagged]] of [[sellers]] sellers cause [[fl_missed]] of the missed shipping deadlines |
| 4. How much do delays hurt reviews? | A lot, and part of it comes from asking for the review too early |
| 5. Do late customers stop buying? | The data cannot settle it |

**To see the results:** download this repository and open `site/index.html` in a browser. It is one interactive page and needs no installation.

## Contents

[Data](#the-data) | [Results](#the-results) | [Recommendations](#what-i-would-recommend) | [Method](#how-it-works) | [Files](#what-is-in-each-folder) | [Run it](#run-it-yourself) | [Tests](#how-i-checked-it) | [Limits](#limits) | [Words used here](#words-used-here)

## The data

The data is real. Olist published it on [its own GitHub](https://github.com/olist/work-at-olist-data) under the MIT License, with customer and company names removed.

| Table | Rows | What it holds |
|---|---|---|
| Orders | 99,441 | Status, and the dates of purchase, shipping, delivery and promise |
| Order items | 112,650 | Product, seller, price, freight and the seller's shipping deadline |
| Payments | 103,886 | Payment type, installments and amount |
| Reviews | 99,224 | Stars from 1 to 5, when the survey was sent and answered |
| Customers | 99,441 | Postcode and state, one row per order |
| Sellers | 3,095 | Postcode and state |
| Products | 32,951 | Category, weight and size |
| Map points | 1,000,163 | Coordinates of postcodes, used for distance |

I analyzed [[orders]] orders: delivered, with a delivery date, and bought from January 2017 to August 2018. **Late** means the parcel arrived on a day after the promised date.

## The results

### 1. A model can promise [[saved]] fewer days

![Average days promised against the share of late orders](docs/images/promise.png)

A delivery date is a trade. Promise more days and fewer orders are late, but customers see a longer wait. The chart shows that trade for three methods. Lower is better.

- **Orange:** Olist's own dates, all moved by the same number of days
- **Green:** a simple rule with one number of days for each state
- **Blue:** my model, which sets a date for each order

At Olist's late rate of [[o_late]], the model promises [[m_days]] days and Olist promised [[o_days]]. That is [[saved]] days less, with a 95% range of [[s_lo]] to [[s_hi]]. The simple rule reaches [[t_days]].

I tested this on [[test_n]] orders from March to August 2018. For each month, the model learned only from earlier orders. This table shows one model setting:

| Month | Orders | Olist: days | Olist: late | Model: days | Model: late |
|---|---|---|---|---|---|
[[month_table]]

**Where it fails:** the model did not see the March 2018 delays coming and did worse than Olist that month. Much of the gain comes from June, when Olist promised far more days than needed. Without any one month, the saving is between [[one_lo]] and [[one_hi]] days.

### 2. Most of the delay happens after the seller has shipped

Each seller has a deadline to hand the parcel to the carrier. In [[carrier_share]] of late orders the seller met it, and the time was lost later. In [[seller_share]] the seller missed it.

### 3. A few sellers miss a third of the deadlines

On average, [[miss_mean]] of orders miss the shipping deadline. [[flagged]] sellers miss it at more than twice that rate. They ship [[fl_orders]] of the orders and cause [[fl_missed]] of the missed deadlines.

A plain ranking would be unfair to small sellers. One late order out of two looks like 50%. That method flags [[naive]] sellers, and [[naive_small]] of them have fewer than five orders. I adjusted each rate for the number of orders behind it.

### 4. Late orders get bad reviews, partly because of when Olist asks

![Average stars by arrival, and by the time the survey was sent](docs/images/reviews.png)

[[low_late]] of late orders get one or two stars. For the others it is [[low_ok]].

Olist sends the survey about [[sent_days]] days after the promised date, even if the parcel has not come. So [[sent_share]] of late customers got it by the day of arrival. Among orders one to four days late, those reviews are [[gap]] stars lower (95% range [[gap_lo]] to [[gap_hi]]) than reviews of orders with the same delay where the survey came after the parcel. The comparison also takes state and month into account.

This is a strong link, but it is not proof. Only an experiment could prove it.

### 5. Whether late customers stop buying is not settled

[[rep_late]] of customers with a late first order bought again within 180 days. For the others it was [[rep_ok]]. That looks like a loss, but so few customers return that the gap could be chance (odds ratio [[rep_or]], 95% range [[rep_lo]] to [[rep_hi]]).

## What I would recommend

1. **Send the survey after the parcel arrives.** Try it on half of the orders first and compare.
2. **Run the model beside the current dates for a month,** with an alert when late orders rise.
3. **Talk to the [[flagged]] flagged sellers** about their shipping deadlines.
4. **Study the carrier routes next.** That is where most late orders lose their time.

## How it works

```mermaid
flowchart LR
  A[Olist's CSV files] --> B[PostgreSQL: raw, clean, mart]
  B --> C[10 SQL analyses]
  B --> D[Statistics in Python]
  B --> E[Delivery date model]
  C --> F[results]
  D --> F
  E --> F
  F --> G[Web page and this README]
```

1. **Load.** A script downloads the CSV files at a fixed version and copies them into PostgreSQL unchanged.
2. **Clean.** SQL gives each column its type, keeps one review per order and finds the middle point of each postcode.
3. **Combine.** SQL builds one table with one row per delivered order.
4. **Analyze.** Ten SQL files each answer one question. Python adds the statistics.
5. **Predict.** The model estimates how many days are enough for 9 in 10 orders, or any other share. It uses distance, states, weight, size, price, and the recent speed of the seller and the route.
6. **Build.** A script writes the results into the web page and this README, so the numbers in the text always match the results.

Three choices worth knowing:

- **The survey's send time, not the answer time.** Customers choose when they answer, and unhappy ones may answer sooner. They do not choose when the survey is sent. Using answer times would have more than doubled the effect.
- **Adjusted seller rates,** so that small sellers are not flagged by chance.
- **A 45-day gap before each test month.** Slow orders finish last, so the newest ones would be missing from training. At the 90% setting the model promises [[q9_days]] days with [[q9_late]] late. Without the gap it promises [[g0_days]] days with [[g0_late]] late. The saving against Olist is about the same ([[g0_saved]] days).

## What is in each folder

| Path | What it does |
|---|---|
| `site/index.html` | The interactive results page |
| `sql/01_clean.sql`, `sql/02_mart.sql` | Clean the data and build the main table |
| `sql/analyses/` | Ten questions in SQL. Each file starts with its question and its limit |
| `src/load.py` | Downloads the data and fills the database |
| `src/findings.py` | Statistics for reviews, sellers and repeat customers |
| `src/promise_model.py` | The delivery date model and its test |
| `src/build.py` | Writes the page and this README |
| `results/` | All results as JSON |
| `templates/` | The page and README before the numbers are filled in |
| `tests/` | Automatic checks |
| `.github/workflows/ci.yml` | Rebuilds and tests everything on GitHub after each change |

## Run it yourself

You need Python 3.12 or newer, Git and PostgreSQL (built and tested on version 16).

```bash
git clone https://github.com/Avi0790/late-by-promise.git
cd late-by-promise
pip install -r requirements.txt
playwright install chromium      # only for the page tests

createdb olist
export OLIST_DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/olist

python src/load.py               # download and load the data
python src/findings.py           # statistics
python src/promise_model.py      # model, takes a few minutes
python src/build.py              # page and README
pytest                           # checks
```

Then open `site/index.html`. On Windows, use `set` in place of `export`.

## How I checked it

- The main results are calculated a second time with pandas, straight from the CSV files and without the project's SQL.
- Tests change future deliveries and check that the model's training data stays the same, so it cannot learn from the future.
- Browser tests open the page on a computer and a phone screen size and move the slider.
- GitHub rebuilds the whole project from the downloaded data and runs all of these after each change.

## Limits

- The data only shows what happened. Links are adjusted for what is recorded, but they are not proof of cause.
- It covers 2017 and 2018. Newer orders could look different.
- There are no costs, profits or carrier names, so I give no estimate in money.
- The model assumes that the seller's shipping deadline is known at checkout. Without it the saving is [[nohand]] days.
- A live system would probably save less than [[saved]] days, because it has to choose its setting before it sees the results.
- Payments equal goods plus freight for [[pay_ok]] of orders. The other [[pay_off]] are listed in analysis 08.

## Words used here

| Word | Meaning |
|---|---|
| Late rate | The share of orders that arrive after the promised date |
| Shipping deadline | The last moment for the seller to hand the parcel to the carrier |
| 95% range | The values that fit the data well. A wide range means less certainty |
| Backtest | Testing a model on past months that it has not seen |
| Quantile model | A model that finds a number of days that is enough for a chosen share of orders, such as 90% |
| Odds ratio | Compares two groups. 1 means no difference, below 1 means less likely |

## License

The code is under the MIT License. The data is under the MIT License, Copyright (c) 2019 Olist (see `DATA-LICENSE.txt`). This project is not affiliated with Olist.

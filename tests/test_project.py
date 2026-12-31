"""The main numbers are calculated a second time here, with pandas from the published CSV files.
None of the project's SQL is used for that, so one mistake cannot hide in both places."""

import pandas as pd
import pytest

from build import DOCS, facts, fill, load
from db import ROOT, connect

CSV = ROOT / "data/olist/datasets"


@pytest.fixture(scope="session")
def own():
    o = pd.read_csv(CSV / "olist_orders_dataset.csv", parse_dates=[3, 4, 5, 6, 7])
    o.columns = ["order_id", "customer_id", "status", "bought", "approved", "handed", "arrived", "promised"]
    i = pd.read_csv(CSV / "olist_order_items_dataset.csv", parse_dates=["shipping_limit_date"])
    g = i.groupby("order_id").agg(limit=("shipping_limit_date", "max"), sellers=("seller_id", "nunique"), seller=("seller_id", "min"))
    r = pd.read_csv(CSV / "olist_order_reviews_dataset.csv", parse_dates=["review_creation_date", "review_answer_timestamp"]).sort_values(["review_answer_timestamp", "review_id"]).drop_duplicates("order_id")
    o = o.merge(pd.read_csv(CSV / "olist_customers_dataset.csv")[["customer_id", "customer_unique_id", "customer_state"]], on="customer_id")
    d = o[(o.status == "delivered") & o.arrived.notna() & (o.bought >= "2017-01-01") & (o.bought < "2018-08-01")]
    d = d.merge(g, on="order_id").merge(r[["order_id", "review_score", "review_creation_date"]], on="order_id", how="left")
    d["days_late"] = (d.arrived.dt.normalize() - d.promised).dt.days
    d["late"] = d.days_late > 0
    d["promised_days"] = (d.promised - d.bought.dt.normalize()).dt.days
    return o, d


def test_every_published_row_is_loaded():
    with connect() as c:
        for table, name in (("orders", "orders"), ("items", "order_items"), ("payments", "order_payments"), ("customers", "customers"), ("sellers", "sellers"), ("products", "products")):
            assert c.execute(f"SELECT count(*) FROM clean.{table}").fetchone()[0] == len(pd.read_csv(CSV / f"olist_{name}_dataset.csv")), table
        assert c.execute("SELECT count(*) FROM clean.reviews").fetchone()[0] == pd.read_csv(CSV / "olist_order_reviews_dataset.csv").order_id.nunique()


def test_headline(own):
    f, d = load("findings"), own[1]
    assert f["orders"] == len(d)
    assert f["late_rate"] == pytest.approx(d.late.mean())
    assert f["avg_promised"] == pytest.approx(d.promised_days.mean())


def test_upper_late_rate_counts_orders_without_a_delivery_date(own):
    o, d = own
    n = o[(o.status == "shipped") & o.arrived.isna() & (o.promised < "2018-08-31") & (o.bought >= "2017-01-01") & (o.bought < "2018-08-01")]
    f = load("findings")
    assert f["never_recorded"] == len(n)
    assert f["late_rate_upper"] == pytest.approx((d.late.sum() + len(n)) / (len(d) + len(n)))


def test_deliveries_really_stop_after_august(own):
    """The reason for leaving August purchases out."""
    a = own[0].arrived.dropna().dt.normalize().value_counts()
    assert a[(a.index >= "2018-08-20") & (a.index <= "2018-08-30")].mean() > 250
    assert a[(a.index >= "2018-09-03") & (a.index <= "2018-09-30")].sum() / 28 < 10


def test_delay_patterns(own):
    d = own[1]
    late = d[d.late]
    rows = {r["situation"]: r["late_orders"] for r in load("findings")["sql"]["02_who_was_late"]["rows"]}
    sole = late[(late.sellers == 1) & late.handed.notna() & (late.arrived >= late.handed)]
    assert rows["late handover"] == (sole.handed > sole.limit).sum()
    assert rows["late after timely handover"] == (sole.handed <= sole.limit).sum()
    assert sum(rows.values()) == len(late)


def test_reviews(own):
    d = own[1].dropna(subset=["review_score"])
    x = load("customers")["reviews"]
    assert x["low_late"] == pytest.approx((d[d.late].review_score <= 2).mean())
    assert x["low_on_time"] == pytest.approx((d[~d.late].review_score <= 2).mean())


def test_survey_timing(own):
    d = own[1].dropna(subset=["review_score"])
    d = d[d.late].assign(first=lambda v: v.review_creation_date.dt.normalize() <= v.arrived.dt.normalize())
    s = load("customers")["survey_timing"]
    assert s["sent_by_arrival_share"] == pytest.approx(d["first"].mean())
    for r in s["by_day"]:
        g = d[(d.days_late == r["days_late"]) & (d["first"] == r["sent_first"])]
        assert (len(g), g.review_score.mean()) == (r["reviews"], pytest.approx(r["score"]))


def test_repeat_purchase(own):
    o, d = own
    o = o.sort_values(["customer_unique_id", "bought", "order_id"])
    first = d[d.order_id.isin(o.drop_duplicates("customer_unique_id").order_id) & (d.arrived < pd.Timestamp("2018-08-29") - pd.Timedelta(days=180))]
    later = o[~o.status.isin(["canceled", "unavailable"])][["customer_unique_id", "order_id", "bought"]]
    j = first[["customer_unique_id", "order_id", "arrived"]].merge(later, on="customer_unique_id", suffixes=("", "_2"))
    back = set(j[(j.order_id != j.order_id_2) & (j.bought > j.arrived) & (j.bought <= j.arrived + pd.Timedelta(days=180))].customer_unique_id)
    rate = first.customer_unique_id.isin(back).groupby(first.late).mean()
    r = load("customers")["repeat"]
    assert (r["late"], r["on_time"]) == (pytest.approx(rate[True]), pytest.approx(rate[False]))


def test_state_rates(own):
    g = own[1].groupby("customer_state").late.agg(["size", "mean"])
    for s in load("operations")["regions"]["states"]:
        assert (s["orders"], s["late"]) == (g.loc[s["state"], "size"], pytest.approx(g.loc[s["state"], "mean"]))


def test_seller_totals(own):
    d = own[1]
    x = d[(d.sellers == 1) & d.handed.notna()]
    g = x.assign(miss=x.handed > x.limit).groupby("seller").miss.agg(["size", "sum"])
    for s in load("operations")["sellers"]["listing"][:40]:
        m = g[g.index.str.startswith(s["id"])]
        assert (s["n"], s["missed"]) == (m["size"].iloc[0], m["sum"].iloc[0])


def test_olist_side_of_the_final_test(own):
    d = own[1][own[1].bought >= "2018-03-01"]
    o = next(r for r in load("policy")["tables"]["final"] if r["key"] == "olist")
    assert (o["orders"], o["late"], o["promised_days"]) == (len(d), pytest.approx(d.late.mean()), pytest.approx(d.promised_days.mean()))


def test_added_day_rules_from_the_raw_files(own):
    """These rules need no model, so they can be checked completely without the project's code."""
    d = own[1][own[1].bought >= "2017-09-01"]
    row = {r["key"]: r for r in load("policy")["tables"]["all"]}
    for k in (0, 1, 2, 3, 5):
        r = row[f"olist_plus_{k}" if k else "olist"]
        assert (r["orders"], r["late"], r["severe"], r["promised_days"]) == (len(d), pytest.approx((d.days_late > k).mean()), pytest.approx((d.days_late > k + 7).mean()), pytest.approx(d.promised_days.mean() + k))


def test_generated_documents_match_the_results():
    t = facts()
    assert (ROOT / "README.md").read_text() == fill((ROOT / "templates/README.md").read_text(), t)
    for d in DOCS:
        assert (ROOT / f"docs/{d}.md").read_text() == fill((ROOT / f"templates/docs/{d}.md").read_text(), t), d

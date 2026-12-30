"""The main numbers are calculated a second time here, with pandas from the published CSV files.
None of the project's SQL is used for that, so one mistake cannot hide in both places."""

import json
import re

import numpy as np
import pandas as pd
import pytest

from build import facts, fill
from db import ROOT, connect, frame
from promise_model import GAP, features, training_set

CSV = ROOT / "data/olist/datasets"


@pytest.fixture(scope="session")
def results():
    return json.loads((ROOT / "results/findings.json").read_text()), json.loads((ROOT / "results/promise.json").read_text())


@pytest.fixture(scope="session")
def mart():
    with connect() as c:
        return frame(c, "SELECT * FROM mart.delivery")


@pytest.fixture(scope="session")
def own():
    o = pd.read_csv(CSV / "olist_orders_dataset.csv", parse_dates=[3, 4, 5, 6, 7])
    o.columns = ["order_id", "customer_id", "status", "bought", "approved", "handed", "arrived", "promised"]
    i = pd.read_csv(CSV / "olist_order_items_dataset.csv", parse_dates=["shipping_limit_date"])
    g = i.groupby("order_id").agg(limit=("shipping_limit_date", "max"), sellers=("seller_id", "nunique"), seller=("seller_id", "min"))
    r = pd.read_csv(CSV / "olist_order_reviews_dataset.csv", parse_dates=["review_creation_date", "review_answer_timestamp"]).sort_values(["review_answer_timestamp", "review_id"]).drop_duplicates("order_id")
    c = pd.read_csv(CSV / "olist_customers_dataset.csv")[["customer_id", "customer_unique_id"]]
    o = o.merge(c, on="customer_id")
    d = o[(o.status == "delivered") & o.arrived.notna() & (o.bought >= "2017-01-01") & (o.bought < "2018-09-01")]
    d = d.merge(g, on="order_id").merge(r[["order_id", "review_score", "review_creation_date"]], on="order_id", how="left")
    d["days_late"] = (d.arrived.dt.normalize() - d.promised).dt.days
    d["late"] = d.days_late > 0
    return o, d


def test_every_published_row_is_loaded():
    with connect() as c:
        for table, name in (("orders", "orders"), ("items", "order_items"), ("payments", "order_payments"), ("customers", "customers"), ("sellers", "sellers"), ("products", "products")):
            assert c.execute(f"SELECT count(*) FROM clean.{table}").fetchone()[0] == len(pd.read_csv(CSV / f"olist_{name}_dataset.csv")), table
        assert c.execute("SELECT count(*) FROM clean.reviews").fetchone()[0] == pd.read_csv(CSV / "olist_order_reviews_dataset.csv").order_id.nunique()


def test_headline(results, own):
    f, d = results[0], own[1]
    assert f["orders"] == len(d)
    assert f["late_rate"] == pytest.approx(d.late.mean())
    assert f["avg_promised"] == pytest.approx((d.promised - d.bought.dt.normalize()).dt.days.mean())


def test_who_was_late(results, own):
    late = own[1][own[1].late]
    rows = {r["situation"]: r["late_orders"] for r in results[0]["sql"]["02_who_was_late"]["rows"]}
    assert rows["Seller missed the handover limit"] == (late.handed > late.limit).sum()


def test_scores(results, own):
    d = own[1].dropna(subset=["review_score"])
    x = results[0]["late_and_score"]
    assert x["low_score_late"] == pytest.approx((d[d.late].review_score <= 2).mean())
    assert x["low_score_on_time"] == pytest.approx((d[~d.late].review_score <= 2).mean())


def test_survey_timing(results, own):
    d = own[1].dropna(subset=["review_score"])
    d = d[d.late].assign(first=lambda v: v.review_creation_date.dt.normalize() <= v.arrived.dt.normalize())
    s = results[0]["survey_timing"]
    assert s["sent_by_arrival_share"] == pytest.approx(d["first"].mean())
    for r in s["by_day"]:
        g = d[(d.days_late == r["days_late"]) & (d["first"] == r["sent_first"])]
        assert (len(g), g.review_score.mean()) == (r["reviews"], pytest.approx(r["score"]))
    # A plain weighted average over days, without regression, must point the same way with a similar size.
    n = d[d.days_late.between(1, 4)]
    by = n.groupby(["days_late", "first"]).review_score.agg(["mean", "size"]).unstack()
    w = 1 / (1 / by["size"][True] + 1 / by["size"][False])
    assert s["gap"] == pytest.approx(np.average(by["mean"][True] - by["mean"][False], weights=w), abs=0.15)


def test_repeat_purchase(results, own):
    o, d = own
    first = d.sort_values(["bought", "order_id"]).drop_duplicates("customer_unique_id")
    first = first[first.arrived < "2018-03-01"]
    j = first[["customer_unique_id", "arrived"]].merge(o[["customer_unique_id", "bought"]], on="customer_unique_id")
    back = set(j[(j.bought > j.arrived) & (j.bought <= j.arrived + pd.Timedelta(days=180))].customer_unique_id)
    rate = first.customer_unique_id.isin(back).groupby(first.late).mean()
    assert results[0]["repeat"]["late"] == pytest.approx(rate[True])
    assert results[0]["repeat"]["on_time"] == pytest.approx(rate[False])


def test_repeat_window_is_fully_observed(own):
    assert own[0].bought.max() > pd.Timestamp("2018-03-01") + pd.Timedelta(days=180)


def test_model_never_trains_on_the_future(mart):
    month = pd.Timestamp("2018-05-01")
    t = training_set(features(mart), month)
    assert t.purchased_at.max() < month - GAP
    assert t.delivered_at.max() < month


def test_changing_the_future_does_not_change_training_data(mart):
    month, d = pd.Timestamp("2018-05-01"), mart.copy()
    later = d.delivered_at >= month
    d.loc[later, "actual_days"] = 999
    pd.testing.assert_frame_equal(training_set(features(mart), month), training_set(features(d), month))


def test_training_features_use_only_what_was_known_then(mart):
    """Change deliveries made in or after February. Training rows bought in January must keep their features."""
    month, d = pd.Timestamp("2018-05-01"), mart.copy()
    d.loc[d.delivered_at >= "2018-02-01", "actual_days"] = 999
    cols = ["order_id", "seller_recent_days", "route_recent_days", "route_recent_q90"]
    a, b = (t[t.purchased_at.dt.strftime("%Y-%m") == "2018-01"][cols].reset_index(drop=True) for t in (training_set(features(mart), month), training_set(features(d), month)))
    assert len(a) > 1000
    pd.testing.assert_frame_equal(a, b)


def test_olist_side_of_the_backtest(results, own):
    d = own[1][own[1].bought >= "2018-03-01"]
    assert results[1]["test_orders"] == len(d)
    assert results[1]["olist"]["late"] == pytest.approx(d.late.mean())


def test_more_days_means_fewer_late_orders(results):
    for c in results[1]["curves"].values():
        c = sorted(c, key=lambda p: p["days"])
        assert all(a["late"] >= b["late"] for a, b in zip(c, c[1:]))


def test_readme_matches_results():
    assert (ROOT / "README.md").read_text() == fill((ROOT / "templates/README.md").read_text(), facts()[0])


def test_page_has_no_gaps_and_says_the_source():
    page = (ROOT / "site/index.html").read_text()
    assert not re.search(r"\[\[\w+\]\]|/\*DATA\*/null|NaN", page.split("base64,")[1].split(")", 1)[1])
    assert "github.com/olist/work-at-olist-data" in page

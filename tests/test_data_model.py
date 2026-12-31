"""Row counts, joins and data quality in PostgreSQL, and strict JSON."""

import json

import pytest

from db import ROOT, clean, connect

ONE = [
    ("one row per order", "SELECT count(*) - count(DISTINCT order_id) FROM mart.delivery"),
    ("no order lost or added by the joins", "SELECT (SELECT count(*) FROM clean.orders o WHERE status = 'delivered' AND delivered_at IS NOT NULL AND purchased_at >= '2017-01-01' AND purchased_at < '2018-08-01' AND EXISTS (SELECT 1 FROM clean.items i WHERE i.order_id = o.order_id)) - (SELECT count(*) FROM mart.delivery)"),
    ("one row per seller and order", "SELECT count(*) - (SELECT count(*) FROM (SELECT DISTINCT order_id, seller_id FROM clean.items) x) FROM mart.seller_order"),
    ("goods value is not multiplied by a join", "SELECT (SELECT sum(price) FROM clean.items) - (SELECT sum(goods_value) FROM mart.seller_order)"),
    ("order value equals its items", "SELECT count(*) FROM mart.delivery d JOIN (SELECT order_id, sum(price) p, sum(freight) f, count(*) n FROM clean.items GROUP BY 1) i USING (order_id) WHERE d.goods_value <> i.p OR d.freight <> i.f OR d.items <> i.n"),
    ("orders with several sellers name none", "SELECT count(*) FROM mart.delivery WHERE sellers > 1 AND (sole_seller_id IS NOT NULL OR seller_missed_limit IS NOT NULL)"),
    ("the lead seller belongs to the order", "SELECT count(*) FROM mart.delivery d WHERE NOT EXISTS (SELECT 1 FROM mart.seller_order s WHERE s.order_id = d.order_id AND s.seller_id = d.lead_seller_id)"),
    ("late means after the promised day", "SELECT count(*) FROM mart.delivery WHERE is_late <> (delivered_at::date > promised_on) OR is_late <> (days_late > 0)"),
    ("nothing arrives before it is bought", "SELECT count(*) FROM mart.delivery WHERE delivered_at < purchased_at"),
    ("impossible times are never attributed", "SELECT count(*) FROM mart.delivery WHERE is_late AND delivery_before_handover AND delay_pattern <> 'cannot be attributed'"),
    ("no August purchase in the analysis table", "SELECT count(*) FROM mart.delivery WHERE purchased_at >= '2018-08-01'"),
    ("orders without a delivery date stay separate", "SELECT count(*) FROM mart.never_recorded JOIN mart.delivery_all USING (order_id)"),
]


@pytest.mark.parametrize("name,sql", ONE, ids=[n for n, _ in ONE])
def test_rule_has_no_exceptions(name, sql):
    with connect() as c:
        assert c.execute(sql).fetchone()[0] == 0


def reject(x):
    raise ValueError(x)


@pytest.mark.parametrize("file", sorted((ROOT / "results").glob("*.json")), ids=lambda p: p.name)
def test_json_is_strict(file):
    json.loads(file.read_text(), parse_constant=reject)


def test_missing_numbers_become_null():
    assert clean({"a": float("nan"), "b": [float("inf"), 1.5], "c": None}) == {"a": None, "b": [None, 1.5], "c": None}


SHAPE = {
    "findings": {"orders": int, "late_rate": float, "late_rate_upper": float, "sql": dict},
    "policy": {"settings": dict, "pilot_added_days": int, "tables": dict, "pairs": dict, "transitions": dict, "regions": dict, "sensitivity": dict, "caps": list, "monitor": list},
    "promise": {"curves": dict, "days_saved": float, "days_saved_ci": list, "checks": dict},
    "operations": {"slowdown": dict, "regions": dict, "sellers": dict, "limit_and_promise": dict},
    "customers": {"reviews": dict, "survey_timing": dict, "repeat": dict},
    "experiments": {"survey": dict, "promise": dict},
    "quality": {"checks": list},
    "cube": {"fields": list, "months": list, "customer_states": list, "seller_states": list, "rows": list},
}


@pytest.mark.parametrize("name", SHAPE)
def test_json_has_the_expected_shape(name):
    v = json.loads((ROOT / f"results/{name}.json").read_text())
    for k, t in SHAPE[name].items():
        assert isinstance(v[k], t), k


def test_rates_are_between_0_and_1():
    p = json.loads((ROOT / "results/policy.json").read_text())
    for r in [r for t in p["tables"].values() for r in t]:
        assert 0 <= r["late_ci"][0] <= r["late"] <= r["late_ci"][1] <= 1
        assert r["late"] + r["on_time"] == pytest.approx(1)


def test_filter_data_adds_up_to_the_table():
    c = json.loads((ROOT / "results/cube.json").read_text())
    rows = [[float(v) for v in r.split(",")] for r in c["rows"]]
    total = {f: sum(r[i + 3] for r in rows) for i, f in enumerate(c["fields"])}
    with connect() as conn:
        n, late, prom, act, miss = conn.execute("SELECT count(*), sum(is_late::int), sum(promised_days), sum(actual_days), count(*) FILTER (WHERE seller_missed_limit) FROM mart.delivery").fetchone()
    assert [total[k] for k in ("orders", "late", "promised", "actual", "missed")] == [n, late, prom, act, miss]


def test_quality_report_counts_what_it_says():
    q = {r["problem"]: r for r in json.loads((ROOT / "results/quality.json").read_text())["checks"]}
    assert q["Orders without items"]["rows"] == 775
    assert q["Orders with several sellers"]["largest_change"] < 0.01

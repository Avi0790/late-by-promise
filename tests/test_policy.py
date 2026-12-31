"""The promise rules: no look into the future, frozen settings, sound arithmetic."""

import json

import numpy as np
import pandas as pd
import pytest

import policy
from db import ROOT, connect, frame
from promise_model import GAP, days_at, features, training_set
from registry import CANDIDATE, MODEL_ALONE, RECOMMENDED, STORED


@pytest.fixture(scope="session")
def d():
    with connect() as c:
        return features(frame(c, "SELECT * FROM mart.delivery_all"))


@pytest.fixture(scope="session")
def result():
    return json.loads((ROOT / "results/policy.json").read_text())


def spoil(d, day):
    """Every outcome from `day` on is replaced by nonsense, and so is every order bought after it."""
    x = d.copy()
    later = x.delivered_at >= day
    x.loc[later, "actual_days"] = 999
    x.loc[later, "delivered_at"] = x.delivered_at[later] + pd.Timedelta(days=400)
    x.loc[x.purchased_at >= day, "promised_days"] = 1
    return x


def test_settings_do_not_change_when_the_future_does(d, monkeypatch):
    """The whole selection runs twice. A small grid keeps it quick; the data path is the real one."""
    small = {k: {**g, "threshold": g["threshold"][:2], "extra_days": g["extra_days"][-2:], "state_rule": ["none"]} for k, g in policy.DESIGNS.items()}
    monkeypatch.setattr(policy, "DESIGNS", small)
    a, ta = policy.develop(d)
    b, tb = policy.develop(spoil(d, policy.FREEZE))
    assert a == b
    assert ta == tb


def test_frozen_settings_are_the_ones_reported(result):
    assert json.loads((ROOT / "config/policy.json").read_text()) == result["settings"]


def test_settings_have_the_best_development_score(result):
    for k in ("first", "second"):
        best = min(result["tried"][k], key=lambda r: r["pinball"])
        assert all(best[s] == v for s, v in result["settings"][k].items())


def test_target_uses_known_outcomes_only(d, result):
    assert policy.target_rate(d) == policy.target_rate(spoil(d, policy.FREEZE)) == result["settings"]["target_late_rate"]


def test_periods_do_not_overlap():
    assert policy.DEV_START < policy.DEV_END <= policy.FREEZE - GAP
    assert policy.FREEZE < policy.END


def test_unfinished_orders_enter_at_their_age(d):
    day = pd.Timestamp("2018-03-01")
    k = policy.known(d, day)
    assert k.purchased_at.max() < day - GAP
    assert k.delivered_at.dropna().max() < day
    open_ = k[k.delivered_at.isna()]
    assert len(open_) > 0
    assert (open_.actual_days == (day - open_.purchased_at.dt.normalize()).dt.days).all()
    assert open_.actual_days.min() >= GAP.days


def test_forecasts_ignore_the_future(d):
    m = pd.DatetimeIndex([pd.Timestamp("2017-09-01")])
    a, b = policy.forecasts(d, m, 0.94), policy.forecasts(spoil(d, m[0]), m, 0.94)
    cols = ["safe", "v1", "mid", "constant", "state", "route"]
    pd.testing.assert_frame_equal(a[cols].reset_index(drop=True), b[cols].reset_index(drop=True))


def test_checkout_safe_model_leaves_the_shipping_limit_out():
    assert "handover_allowed_days" not in policy.SAFE
    assert not {"approved_at", "handed_over_at", "delivered_at", "promised_days", "promised_on"} & set(policy.SAFE)


def test_calibration_uses_matured_forecasts_only(d):
    m = pd.Timestamp("2017-12-01")
    f = d[(d.purchased_at >= "2017-07-01") & (d.purchased_at < "2018-01-01")].assign(safe=20.0)
    assert policy.calibration(f, m, 0.94, "both ways") == policy.calibration(spoil(f, m), m, 0.94, "both ways")


def test_state_rule_raise_only_never_lowers_a_date(d):
    f = d[(d.purchased_at >= "2017-07-01") & (d.purchased_at < "2018-01-01")].assign(safe=20.0)
    nat, states = policy.calibration(f, pd.Timestamp("2017-12-01"), 0.94, "raise only")
    assert states and min(states.values()) >= nat


def test_smallest_shift_reaches_the_target():
    rng = np.random.default_rng(0)
    y, p = rng.integers(1, 40, 5000), rng.normal(15, 4, 5000)
    s = policy.smallest_shift(y, p, 0.9)
    assert (y > np.ceil(p + s)).mean() <= 0.1 < (y > np.ceil(p + s - 0.25)).mean()


def test_monitor_knows_each_answer_on_its_date():
    """Late parcels count on their due date. When they arrive afterwards makes no difference."""
    f = pd.DataFrame({"purchased_at": pd.date_range("2018-01-01", periods=600, freq="h"), "mid": 7.0, "actual_days": 5})
    f.loc[::3, "actual_days"] = 9
    g = f.assign(actual_days=f.actual_days.replace(9, 60))
    days = pd.date_range("2018-01-08", "2018-02-05", freq="W-MON")
    pd.testing.assert_frame_equal(policy.monitor(f, days), policy.monitor(g, days))


def test_alarm_weeks_do_not_become_normal():
    w = pd.DataFrame({"monday": pd.date_range("2017-01-02", periods=40, freq="W-MON"), "parcels": 1000, "share": [0.3, 0.31, 0.29, 0.3] * 5 + [0.6] * 20})
    assert policy.alarms(w, 3.0, True).alarm[20:].all()
    assert not policy.alarms(w, 3.0, False).alarm.iloc[-1]  # the first design got used to the bad weeks


def test_pinball_by_hand():
    assert policy.pinball([10, 10], [8, 14], 0.9) == pytest.approx((0.9 * 2 + 0.1 * 4) / 2)


def test_no_reading_outside_the_measured_range():
    c = [{"late": 0.05, "days": 20}, {"late": 0.10, "days": 16}]
    assert days_at(c, 0.075) == pytest.approx(18)
    assert days_at(c, 0.04) is None and days_at(c, 0.11) is None and days_at([], 0.05) is None


def test_more_days_means_fewer_late_orders():
    for c in json.loads((ROOT / "results/promise.json").read_text())["curves"].values():
        c = sorted(c, key=lambda p: p["days"])
        assert all(a["late"] >= b["late"] for a, b in zip(c, c[1:]))


def test_old_training_set_never_sees_the_future(d):
    m = pd.Timestamp("2018-05-01")
    t = training_set(d, m)
    assert t.purchased_at.max() < m - GAP and t.delivered_at.max() < m


def test_tables_match_the_stored_promises(result):
    with connect() as c:
        t = frame(c, "SELECT d.actual_days, p.* FROM mart.policy_order p JOIN mart.delivery d USING (order_id)")
    row = {r["key"]: r for r in result["tables"]["all"]}
    for k in STORED:
        assert (row[k]["orders"], row[k]["late"], row[k]["promised_days"]) == (len(t), pytest.approx((t.actual_days > t[k]).mean()), pytest.approx(t[k].mean())), k


@pytest.fixture(scope="session")
def orders():
    with connect() as c:
        return frame(c, "SELECT d.*, p.* FROM mart.policy_order p JOIN mart.delivery d USING (order_id)").loc[:, lambda x: ~x.columns.duplicated()]


def test_extend_only_never_shortens_and_respects_the_cap(orders, result):
    e = orders[CANDIDATE] - orders.promised_days
    assert e.min() >= 0
    assert e.max() <= result["settings"]["extension_cap"]
    longer = orders[MODEL_ALONE] > orders.promised_days
    assert (e[longer] > 0).all() and (e[~longer] == 0).all()


def test_transitions_add_up_and_explain_the_late_rates(orders, result):
    late0 = orders.actual_days > orders.promised_days
    for x in result["transitions"]["all"]:
        m, late1 = x["matrix"], orders.actual_days > orders[x["rule"]]
        assert sum(m.values()) == x["orders"] == len(orders)
        assert m == {"on_time_to_on_time": (~late0 & ~late1).sum(), "on_time_to_late": (~late0 & late1).sum(), "late_to_on_time": (late0 & ~late1).sum(), "late_to_late": (late0 & late1).sum()}
        change = next(r for r in result["tables"]["all"] if r["key"] == x["rule"])["vs_olist"]["late"]["difference"]
        assert (m["on_time_to_late"] - m["late_to_on_time"]) / x["orders"] == pytest.approx(change)
        assert x["extended"] + x["shortened"] + x["unchanged"] == pytest.approx(1)
        assert x["actual_days"] == pytest.approx(orders.actual_days.mean())  # a rule never moves an arrival


def test_added_days_come_from_known_outcomes_only(d):
    m = pd.Timestamp("2017-12-01")
    assert policy.state_shift(d, m, 0.94) == policy.state_shift(spoil(d, m), m, 0.94)
    assert min(policy.state_shift(d, m, 0.94)[1].values()) >= 0


def test_the_pilot_number_follows_its_rule(result):
    late = {r["key"]: r["late"] for r in result["tables"]["all"]}
    target = result["settings"]["target_late_rate"]
    first = min(k for k in policy.SHIFTS if late[f"olist_plus_{k}"] <= target)
    assert result["pilot_added_days"] == first
    assert RECOMMENDED == f"olist_plus_{first}"
    chosen = min(x["days"] for x in result["tried"]["added_days"] if x["days"] and x["late"] <= target)
    assert result["settings"]["added_days"] == chosen


def test_no_number_is_chosen_when_none_is_good_enough():
    assert policy.fewest_days({1: 0.09, 2: 0.07, 3: 0.06, 5: 0.05}, 0.06)[0] == 3
    days, why = policy.fewest_days({1: 0.09, 2: 0.08, 5: 0.07}, 0.06)
    assert days is None
    assert "no eligible number" in why and "7.0%" in why


def test_choice_by_period_from_the_orders(orders, result):
    row = {p["period"]: p for p in result["pilot_evidence"]["periods"]}
    cut = orders.purchased_at.between("2018-01-15", "2018-03-01", inclusive="left")
    for name, g in (("All eleven months", orders), ("15 January to 28 February 2018", orders[cut]), ("Without 15 January to 28 February", orders[~cut])):
        late = {k: (g.actual_days > g.promised_days + k).mean() for k in policy.SHIFTS}
        assert row[name]["orders"] == len(g)
        assert row[name]["chosen"] == next((k for k in policy.SHIFTS if late[k] <= 0.06), None)


def test_temporary_rule_by_hand(orders, result):
    v = result["pilot_evidence"]["temporary"]
    week = policy.week_of(orders.purchased_at).dt.strftime("%Y-%m-%d")
    on = week.isin(v["alarm_weeks"])
    assert v["share_in_alarm"]["all"] == pytest.approx(on.mean())
    for r in v["rules"]:
        assert r["all"]["late"] == pytest.approx((orders.actual_days > orders.promised_days + on * r["days_in_alarm"]).mean())


def test_alarm_without_a_model_ignores_the_future(d):
    m = pd.DatetimeIndex([pd.Timestamp("2017-12-01")])
    a, b = policy.state_median(d, m), policy.state_median(spoil(d, m[0]), m)
    assert (a.mid.to_numpy() == b.mid.to_numpy()).all()


def test_a_rule_that_only_extends_cannot_make_a_state_worse(result):
    for k in (RECOMMENDED, CANDIDATE):
        for w in result["tables"].values():
            assert all(s["change"] <= 0 for s in next(r for r in w if r["key"] == k)["states"])


def test_periods_split_the_orders(result):
    w = result["windows"]
    assert w["early"]["orders"] + w["middle"]["orders"] + w["final"]["orders"] == w["all"]["orders"]


def test_long_runs_of_weeks_keep_the_sample_size(orders):
    for n in (1, 2, 4, 8):
        i = policy.block_draws(orders, n, 5)
        assert all(0.7 * len(orders) < len(x) < 1.3 * len(orders) for x in i)


def test_region_advice_follows_its_rule(result):
    for rows in result["regions"].values():
        for r in rows:
            clear = r["late_change"]["ci"][1] < 0 and r["orders"] >= 1000
            assert r["advice"] == ("withhold" if not clear else "test" if r["mean_extension"] <= 2 else "test and watch sales")

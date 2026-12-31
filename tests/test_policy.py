"""The promise rules: no look into the future, frozen settings, sound arithmetic."""

import json

import numpy as np
import pandas as pd
import pytest

import policy
from db import ROOT, connect, frame
from promise_model import GAP, days_at, features, training_set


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


def test_table_matches_the_stored_promises(result):
    with connect() as c:
        t = frame(c, "SELECT d.actual_days, p.* FROM mart.policy_order p JOIN mart.delivery d USING (order_id)")
    for key, col in (("policy", "policy_days"), ("v1_model", "v1_days"), ("state", "state_days")):
        r = next(x for x in result["table"] if x["key"] == key)
        assert r["late"] == pytest.approx((t.actual_days > t[col]).mean())
        assert r["promised_days"] == pytest.approx(t[col].mean())


def test_no_large_state_gets_worse(result):
    """A guardrail for release: it fails if the model raises the late rate in a state with enough orders."""
    assert [s["state"] for s in result["states"] if s["v1_model"]["late"] > s["olist"]["late"]] == []

"""python src/policy.py  ->  results/policy.json, config/policy.json, table mart.policy_order

What would a delivery-promise rule, fixed in advance, have done?

Timeline (nothing below may cross these lines; tests/ checks it by changing the future):
  DEVELOPMENT  orders bought 1 Sep 2017 to 14 Jan 2018. Their outcomes were known on the freeze date.
  FREEZE       1 March 2018. Target, safety rules and settings are chosen here and written to config/policy.json.
  FINAL TEST   orders bought 1 March to 31 July 2018. Scored once. No setting depends on it.

Inside both periods the rule works as it would in real life:
  every month   the model is fitted again on orders bought at least 45 days earlier
  every month   a correction in days is measured on the last 90 days of known outcomes (model forecasts made before those outcomes)
  every Monday  a monitor compares how many parcels miss their predicted middle date with the 8 weeks before

Outcomes not known yet: an order bought more than 45 days ago and still under way enters at its present age. That is a
lower limit, and because the target quantile is far below 45 days the quantile stays right. Version 1 dropped them.
"""

from __future__ import annotations

import itertools
import json
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from db import ROOT, connect, frame, write_json
from promise_model import CAT, GAP, NUM, features, recent

SAFE = [c for c in NUM if c != "handover_allowed_days"]
FREEZE, DEV_START, DEV_END, END = (pd.Timestamp(x) for x in ("2018-03-01", "2017-09-01", "2018-01-15", "2018-08-01"))
FIRST_FIT = pd.Timestamp("2017-05-01")
SEVERE = 7  # more than 7 days after the promise
DAY = pd.Timedelta(days=1)

# Two designs. The first one failed its final test, and that result stays in the report. Its faults show in development
# data alone: the correction arrives 45 days late, and the monitor counted Black Friday as normal from then on. The second design
# makes the correction optional and keeps alarm weeks out of the usual level (standard practice in process control).
# Its settings also come from development data only, but it was drawn up after the first final score had been seen.
# So its final score is weaker evidence than a first look. The documents say so.
DESIGNS = {
    "first": {"correction": [True], "state_rule": ["none", "raise only", "both ways"], "clean_level": [False], "threshold": [2.0, 3.0, 4.0], "extra_days": [0, 2, 4, 6]},
    "second": {"correction": [False, True], "state_rule": ["none", "raise only", "both ways"], "clean_level": [True], "threshold": [2.0, 3.0, 4.0], "extra_days": [0, 2, 4, 6, 8, 10]},
}


def known(d: pd.DataFrame, asof: pd.Timestamp, gap: pd.Timedelta = GAP) -> pd.DataFrame:
    """Orders old enough to learn from on `asof`. Anything still under way on that day enters at its age."""
    k = d[d.purchased_at < asof - gap].copy()
    age = (asof - k.purchased_at.dt.normalize()).dt.days
    k["actual_days"] = np.where(k.delivered_at < asof, k.actual_days, age)
    k["delivered_at"] = k.delivered_at.where(k.delivered_at < asof)
    return k


def with_history(k: pd.DataFrame) -> pd.DataFrame:
    return pd.concat([recent(k, g, m) for m, g in k.groupby(k.purchased_at.dt.to_period("M").dt.to_timestamp())])


def fit(k: pd.DataFrame, num: list[str], q: float) -> HistGradientBoostingRegressor:
    h = HistGradientBoostingRegressor(loss="quantile", quantile=q, learning_rate=0.06, max_iter=200, max_leaf_nodes=20, min_samples_leaf=150, categorical_features="from_dtype", random_state=1, early_stopping=False)
    return h.fit(k[num + CAT], k.actual_days)


def forecasts(d: pd.DataFrame, months: pd.DatetimeIndex, tau: float) -> pd.DataFrame:
    """For every month: forecasts for its orders, made from what was known on its first day."""
    out = []
    for m in months:
        k = known(d, m)
        tr, te = with_history(k), recent(d[d.delivered_at < m], d[(d.purchased_at >= m) & (d.purchased_at < m + pd.offsets.MonthBegin())], m)
        for name, num, q in (("v1", NUM, tau), ("safe", SAFE, tau), ("mid", SAFE, 0.5), ("low", SAFE, 0.1), ("high", SAFE, 0.9)):
            te[name] = fit(tr, num, q).predict(te[num + CAT])
        w = k[k.purchased_at >= m - GAP - pd.Timedelta(days=180)]  # simple rules look back half a year
        te["constant"] = np.ceil(w.actual_days.quantile(tau))
        s = w.groupby("customer_state", observed=True).actual_days
        te["state"] = np.ceil(te.customer_state.map(s.quantile(tau)[s.size() >= 50]).astype(float)).fillna(te.constant)
        r = w.groupby(["seller_state", "customer_state"], observed=True).actual_days
        te["route"] = np.ceil(r.quantile(tau)[r.size() >= 100].reindex(pd.MultiIndex.from_frame(te[["seller_state", "customer_state"]])).to_numpy())
        te["route"] = te.route.fillna(te.state)
        out.append(te)
    return pd.concat(out)


def smallest_shift(actual: np.ndarray, pred: np.ndarray, tau: float) -> float:
    """The fewest days to add so that the share late is at most 1 - tau."""
    for s in np.arange(-10, 40.01, 0.25):
        if (actual > np.ceil(pred + s)).mean() <= 1 - tau:
            return float(s)
    return 40.0


def calibration(f: pd.DataFrame, m: pd.Timestamp, tau: float, rule: str, col: str = "safe") -> tuple[float, dict]:
    """Correction for month m from the 90 days of forecasts whose outcomes were known on its first day."""
    k = known(f, m)
    k = k[k.purchased_at >= m - GAP - pd.Timedelta(days=90)]
    if len(k) < 500:
        return 0.0, {}
    nat = smallest_shift(k.actual_days.to_numpy(), k[col].to_numpy(), tau)
    states = {}
    for st, g in k.groupby("customer_state", observed=True) if rule != "none" else []:
        if len(g) >= 200:  # smaller states keep the national correction
            own = smallest_shift(g.actual_days.to_numpy(), g[col].to_numpy(), tau)
            states[st] = nat + (own - nat) * len(g) / (len(g) + 300)
            if rule == "raise only":
                states[st] = max(nat, states[st])
    return nat, states


def monitor(f: pd.DataFrame, mondays: pd.DatetimeIndex) -> pd.DataFrame:
    """Each Monday: of the parcels whose predicted middle date fell in the last 7 days, how many had not come by it?

    The answer is known on that date whether or not a parcel has arrived since, so no outcome has to be waited for.
    """
    mid = np.ceil(f.mid)
    due = f.purchased_at.dt.normalize() + pd.to_timedelta(mid + 1, unit="D")  # the day after the middle date
    miss = (f.actual_days > mid).to_numpy()
    rows = []
    for t in mondays:
        i = ((due <= t) & (due > t - 7 * DAY)).to_numpy()
        rows.append({"monday": t, "parcels": int(i.sum()), "share": float(miss[i].mean()) if i.sum() >= 50 else np.nan})
    return pd.DataFrame(rows)


def alarms(w: pd.DataFrame, threshold: float, clean_level: bool) -> pd.DataFrame:
    """Compare each week with the median of 8 earlier ones, leaving out the latest 2 so that a slow start does not hide
    itself. With `clean_level`, weeks in alarm never count as usual. On above the threshold, off again below half of it."""
    on, rows, usable = False, [], []
    for i, x in enumerate(w.itertuples()):
        past = np.array([v for j, v in usable if j <= i - 3][-8:])
        level, z = np.nan, np.nan
        if len(past) >= 6 and np.isfinite(x.share):
            level = np.median(past)
            spread = 1.4826 * np.median(np.abs(past - level))
            z = (x.share - level) / np.sqrt(spread**2 + level * (1 - level) / max(x.parcels, 1))
        on = bool(np.isfinite(z) and (z > threshold / 2 if on else z > threshold))
        if np.isfinite(x.share) and not (clean_level and on):
            usable.append((i, x.share))
        rows.append({"usual": level, "z": z, "alarm": on})
    return pd.concat([w.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def week_of(t: pd.Series) -> pd.Series:
    return t.dt.normalize() - pd.to_timedelta(t.dt.dayofweek, unit="D")


def promise(f: pd.DataFrame, months, w: pd.DataFrame, tau: float, s: dict, base: str = "safe") -> pd.DataFrame:
    """The rule itself: forecast + correction (+ days while the monitor is on), rounded up to a whole day."""
    out = f[f.purchased_at.dt.to_period("M").dt.to_timestamp().isin(months)].copy()
    shift = np.zeros(len(out))
    key = out.purchased_at.dt.to_period("M").dt.to_timestamp()
    for m in months if s["correction"] else []:
        nat, states = calibration(f, m, tau, s["state_rule"], base)
        i = (key == m).to_numpy()
        shift[i] = out.customer_state[i].astype(str).map(states).fillna(nat)
    out["correction"] = shift
    out["alarm"] = week_of(out.purchased_at).map(alarms(w, s["threshold"], s["clean_level"]).set_index("monday").alarm).fillna(False).astype(bool)
    out["without_guard"] = np.ceil(out[base] + shift).clip(1)
    out["policy"] = out.without_guard + np.where(out.alarm, s["extra_days"], 0)
    return out


def pinball(actual, promise_, tau) -> float:
    e = np.asarray(actual, float) - np.asarray(promise_, float)
    return float(np.maximum(tau * e, (tau - 1) * e).mean())


def score(t: pd.DataFrame, col: str, tau: float) -> dict:
    y, p = t.actual_days.to_numpy(), t[col].to_numpy(float)
    late = y > p
    return {"orders": len(t), "promised_days": p.mean(), "actual_days": y.mean(), "late": late.mean(), "on_time": 1 - late.mean(), "pinball": pinball(y, p, tau), "gap_to_target": late.mean() - (1 - tau),
            "days_late_when_late": (y - p)[late].mean() if late.any() else None, "severe": (y - p > SEVERE).mean()}


def by_month(t: pd.DataFrame, col: str, tau: float) -> list[dict]:
    return [{"month": m, **score(g, col, tau)} for m, g in t.groupby(t.purchased_at.dt.strftime("%Y-%m"))]


def week_draws(t: pd.DataFrame, n: int = 1000, seed: int = 3):
    """Whole weeks are drawn again, because orders in one week share the same traffic."""
    k = week_of(t.purchased_at).to_numpy()
    g = [np.flatnonzero(k == w) for w in np.unique(k)]
    rng = np.random.default_rng(seed)
    return [np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))]) for _ in range(n)]


def paired(t: pd.DataFrame, a: str, b: str, tau: float, draws) -> dict:
    """Both rules on the same orders. Differences are a minus b."""
    y = t.actual_days.to_numpy(float)
    pa, pb = t[a].to_numpy(float), t[b].to_numpy(float)
    e = {"days": pa - pb, "late": (y > pa).astype(float) - (y > pb), "pinball": np.maximum(tau * (y - pa), (tau - 1) * (y - pa)) - np.maximum(tau * (y - pb), (tau - 1) * (y - pb))}
    return {k: {"difference": v.mean(), "ci": list(np.quantile([v[i].mean() for i in draws], [0.025, 0.975]))} for k, v in e.items()}


def target_rate(d: pd.DataFrame) -> float:
    """The rule for the target, written before the final test: no worse than Olist itself was. Olist's late rate on
    orders whose outcome was known on the freeze date, rounded to a whole percent."""
    k = known(d, FREEZE)
    k = k[k.purchased_at >= "2017-03-01"]
    return round(float((k.actual_days > k.promised_days).mean()), 2)


def develop(d: pd.DataFrame) -> tuple[dict, dict]:
    """Choose every setting from what was known on the freeze date. `d` is cut here, so later data cannot be seen."""
    d = known(d, FREEZE)
    d["delivered_at"] = d.delivered_at.fillna(FREEZE + 3650 * DAY)
    late = target_rate(d)
    tau = 1 - late
    f = forecasts(d, pd.date_range(FIRST_FIT, DEV_END, freq="MS"), tau)
    months = pd.date_range(DEV_START, DEV_END, freq="MS")
    w = monitor(f, pd.date_range("2017-05-01", DEV_END, freq="W-MON"))
    chosen, tried = {}, {}
    for name, grid in DESIGNS.items():
        rows = []
        for v in itertools.product(*grid.values()):
            s = dict(zip(grid, v))
            if (s["extra_days"] == 0 and s["threshold"] != grid["threshold"][0]) or (not s["correction"] and s["state_rule"] != "none"):
                continue  # the same rule under another name
            x = score(promise(f, months, w, tau, s), "policy", tau)
            rows.append({**s, **{k: x[k] for k in ("pinball", "late", "promised_days")}})
        best = min(rows, key=lambda x: x["pinball"])
        chosen[name], tried[name] = {k: best[k] for k in grid}, rows
    g = f[f.purchased_at >= DEV_START].assign(olist=lambda x: x.promised_days, v1_model=lambda x: np.ceil(x.v1))
    tried["reference"] = [{"rule": k, **{m: score(g, k, tau)[m] for m in ("pinball", "late", "promised_days")}} for k in ("olist", "constant", "state", "route", "v1_model")]
    return {"freeze_date": "2018-03-01", "target_late_rate": late, "chosen_by": "lowest pinball loss on orders bought 2017-09-01 to 2018-01-14", **chosen}, tried


def main() -> None:
    with connect() as c:
        raw = frame(c, "SELECT * FROM mart.delivery_all")
    d = features(raw)
    s, tried = develop(d)
    (ROOT / "config").mkdir(exist_ok=True)
    (ROOT / "config/policy.json").write_text(json.dumps(s, indent=1) + "\n")
    tau, one, s = 1 - s["target_late_rate"], s["first"], {**s, **s["second"]}
    settings = json.loads((ROOT / "config/policy.json").read_text())
    print(settings)
    allm = pd.date_range(FIRST_FIT, "2018-08-01", freq="MS")
    f = forecasts(d, allm, tau)
    w = monitor(f, pd.date_range("2017-05-01", "2018-08-27", freq="W-MON"))
    months = pd.date_range(FREEZE, "2018-08-01", freq="MS")
    t = promise(f, months, w, tau, s)
    t["first_design"] = promise(f, months, w, tau, one).policy
    st = promise(f, months, w, tau, {**s, "state_rule": "none"}, "state")
    t["state_guarded"], t["olist"] = st.policy, t.promised_days.astype(float)
    t["v1_model"] = np.ceil(t.v1).clip(1)
    t["safe_uncorrected"] = np.ceil(t.safe).clip(1)
    august, t = t[t.purchased_at >= END], t[t.purchased_at < END]
    draws = week_draws(t)
    rules = {"olist": "Olist's dates", "constant": "One number for everyone", "state": "Quantile by customer state", "route": "Quantile by route", "v1_model": "Version 1 model", "first_design": "First guarded design (failed)", "policy": "Second guarded design"}
    extra = {"safe_uncorrected": "Checkout-safe model, no correction", "state_guarded": "State quantile with the same monitor"}
    table = []
    for c_, n in {**rules, **extra}.items():
        m = by_month(t, c_, tau)
        worst = max(m, key=lambda x: x["late"])
        y, p = t.actual_days.to_numpy(), t[c_].to_numpy(float)
        ci = lambda v: list(np.quantile([v[i].mean() for i in draws], [0.025, 0.975]))  # noqa: B023
        table.append({"key": c_, "name": n, "main": c_ in rules, **score(t, c_, tau), "late_ci": ci((y > p).astype(float)), "days_ci": ci(p), "worst_month": worst["month"], "worst_month_late": worst["late"], "months": m, "vs_olist": None if c_ == "olist" else paired(t, c_, "olist", tau, draws)})
    buffer = t.purchased_at.between("2018-05-23", "2018-06-11", inclusive="left")
    normal = ~t.purchased_at.between("2018-03-01", "2018-04-01", inclusive="left")
    states = []
    for g_, g in t.groupby("customer_state", observed=True):
        if len(g) < 300:
            continue
        dr = week_draws(g, 500)
        states.append({"state": g_, "orders": len(g), **{k: {x: score(g, k, tau)[x] for x in ("promised_days", "late", "severe")} for k in ("olist", "v1_model", "policy")}, "late_change": paired(g, "policy", "olist", tau, dr)["late"]})
    cross = np.column_stack([t.low, t.mid, t.high])
    fixed = np.sort(cross, axis=1)
    first_alarm = alarms(w, one["threshold"], one["clean_level"]).alarm
    w = alarms(w, s["threshold"], s["clean_level"]).assign(first_alarm=first_alarm)
    out = {"settings": settings, "tried": tried, "table": table, "states": states, "v1_vs": {k: paired(t, "v1_model", k, tau, draws) for k in ("constant", "state", "route", "safe_uncorrected")},
           "policy_vs": {k: paired(t, "policy", k, tau, draws) for k in ("v1_model", "state", "without_guard", "state_guarded", "first_design")},
           "without_olists_strike_buffer": {"orders": int((~buffer).sum()), **{k: score(t[~buffer], k, tau) for k in ("olist", "policy")}},
           "march": {k: score(t[~normal], k, tau) for k in ("olist", "without_guard", "policy", "state")}, "other_months": {k: score(t[normal], k, tau) for k in ("olist", "without_guard", "policy", "state")},
           "alarm_weeks": {k: score(g, k, tau) for k in ("olist", "without_guard", "policy") for g in [t[t.alarm]] if len(g)},
           "august_not_used": {"orders": len(august), **{k: score(august, k, tau) for k in ("olist", "policy")}},
           "interval_10_90": {"asked": 0.8, "got": float(((t.actual_days >= np.floor(fixed[:, 0])) & (t.actual_days <= np.ceil(fixed[:, 2]))).mean()), "orders_with_crossing": float((np.diff(cross, axis=1) < 0).any(axis=1).mean())},
           "monitor": w[w.monday >= "2017-08-01"].assign(monday=lambda x: x.monday.dt.strftime("%Y-%m-%d")).to_dict("records"),
           "corrections": [{"month": m.strftime("%Y-%m"), "national": calibration(f, m, tau, one["state_rule"])[0]} for m in months]}
    write_json("policy", out)
    keep = t[["order_id", "policy", "first_design", "v1_model", "state", "route", "constant", "alarm"]]
    with connect() as c:
        c.execute("DROP TABLE IF EXISTS mart.policy_order; CREATE TABLE mart.policy_order (order_id text PRIMARY KEY, policy_days int, first_design_days int, v1_days int, state_days int, route_days int, constant_days int, alarm boolean)")
        with c.cursor() as cur, cur.copy("COPY mart.policy_order FROM STDIN") as cp:
            for r in keep.itertuples(index=False):
                cp.write_row([r[0], *(int(v) for v in r[1:7]), bool(r[7])])
    show = pd.DataFrame([{k: r[k] for k in ("key", "promised_days", "late", "pinball", "severe", "days_late_when_late", "worst_month_late")} for r in table])
    print(show.round(4).to_string())


if __name__ == "__main__":
    main()

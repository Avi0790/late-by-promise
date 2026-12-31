"""python src/promise_model.py  ->  results/promise.json      RETROSPECTIVE trade-off, not a deployable result

Question: looking back, how much room was there to promise an earlier date without being late more often?

This compares whole curves, read at the late rate Olist turned out to have. Nobody knew that rate in advance, so the
answer is an upper-level view of what is possible. src/policy.py asks the practical question: what would a rule fixed in
advance have done?

For each month from March to July 2018 a model learns from the past and sets a delivery promise for that month's
orders. A promise is a high quantile of delivery time. Raising the quantile gives safer, longer promises, so each
method draws a curve: average days promised against share late. Olist's real promise is one point, extended to a
curve by moving every date by the same number of days.

No look into the future: an order can be used for training only if it was bought at least 45 days before the test month
and delivered before it. Slow orders finish last, so without the gap the recent ones would be missing from training.
The check "without_gap" measures what that does: shorter promises, more late orders, about the same saving.
"""

from __future__ import annotations

import json
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")  # on shared machines, more threads made this 100 times slower

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from db import connect, frame, write_json

MONTHS = pd.date_range("2018-03-01", "2018-07-01", freq="MS")
QUANTILES = [0.70, 0.80, 0.85, 0.90, 0.925, 0.95, 0.97, 0.98]
GAP = pd.Timedelta(days=45)
NUM = ["distance_km", "same_state", "log_weight", "log_volume", "freight", "log_value", "items", "sellers", "weekday", "handover_allowed_days", "seller_recent_days", "route_recent_days", "route_recent_q90"]
CAT = ["customer_state", "seller_state"]


def features(d: pd.DataFrame) -> pd.DataFrame:
    d = d.sort_values("purchased_at").reset_index(drop=True)
    d["same_state"] = (d.customer_state == d.seller_state).astype(float)
    for a, b in (("log_weight", "weight_g"), ("log_volume", "volume_cm3"), ("log_value", "goods_value")):
        d[a] = np.log1p(d[b].astype(float))
    d["weekday"] = d.purchased_at.dt.dayofweek
    d["handover_allowed_days"] = (d.handover_limit_at - d.purchased_at).dt.total_seconds() / 86400
    for c in CAT:
        d[c] = pd.Categorical(d[c])
    return d


def recent(train: pd.DataFrame, orders: pd.DataFrame, asof: pd.Timestamp) -> pd.DataFrame:
    """Recent speed of the seller and of the route, from orders delivered in the 60 days before `asof`."""
    w = train[(train.delivered_at < asof) & (train.delivered_at >= asof - pd.Timedelta(days=60))]
    o = orders.copy()
    o["seller_recent_days"] = o.lead_seller_id.map(((w.handed_over_at - w.purchased_at).dt.total_seconds() / 86400).groupby(w.lead_seller_id).median())
    g = w.groupby(["seller_state", "customer_state"], observed=True).actual_days
    key = pd.MultiIndex.from_frame(o[["seller_state", "customer_state"]])
    enough = g.size() >= 20
    o["route_recent_days"], o["route_recent_q90"] = g.median()[enough].reindex(key).to_numpy(), g.quantile(0.9)[enough].reindex(key).to_numpy()
    return o


def training_set(d: pd.DataFrame, month: pd.Timestamp, gap: pd.Timedelta = GAP) -> pd.DataFrame:
    """Orders with recent-speed features built month by month, so training rows see only their own past."""
    usable = d[(d.purchased_at < month - gap) & (d.delivered_at < month)]
    return pd.concat([recent(usable, g, m) for m, g in usable.groupby(usable.purchased_at.dt.to_period("M").dt.to_timestamp())])


def curve_point(promise: np.ndarray, actual: np.ndarray) -> dict:
    return {"days": float(promise.mean()), "late": float((actual > promise).mean())}


def days_at(curve: list[dict], late: float) -> float | None:
    """Days promised at a late rate, read between measured points. None outside them: np.interp would silently repeat the end point."""
    c = sorted(curve, key=lambda p: p["late"])
    if not c or not c[0]["late"] <= late <= c[-1]["late"]:
        return None
    return float(np.interp(late, [p["late"] for p in c], [p["days"] for p in c]))


def backtest(d: pd.DataFrame, num: list[str], quantiles: list[float], gap: pd.Timedelta = GAP) -> pd.DataFrame:
    parts = []
    for m in MONTHS:
        tr, te = training_set(d, m, gap), recent(d[d.delivered_at < m], d[(d.purchased_at >= m) & (d.purchased_at < m + pd.offsets.MonthBegin())], m)
        out = te[["order_id", "customer_state", "seller_state", "actual_days", "promised_days", "purchased_at", "delivered_at"]].copy()
        g, overall = tr.groupby("customer_state", observed=True).actual_days, tr.actual_days
        for q in quantiles:
            out[f"state_{q}"] = np.ceil(te.customer_state.map(g.quantile(q)).astype(float).fillna(overall.quantile(q)))
            h = HistGradientBoostingRegressor(loss="quantile", quantile=q, learning_rate=0.06, max_iter=200, max_leaf_nodes=20, min_samples_leaf=150, categorical_features="from_dtype", random_state=1, early_stopping=False)
            h.fit(tr[num + CAT], tr.actual_days)
            out[f"model_{q}"] = np.ceil(h.predict(te[num + CAT])).clip(1)
        parts.append(out)
    t = pd.concat(parts)
    cols = [f"model_{q}" for q in sorted(quantiles)]
    raw = t[cols].to_numpy()
    t["crossed"], t["crossed_days"] = (np.diff(raw, axis=1) < 0).any(axis=1), np.maximum(0, -np.diff(raw, axis=1).min(axis=1))
    t[cols] = np.sort(raw, axis=1)  # each quantile is fitted alone, so a 95% date can come out before a 90% date; sorting repairs that
    return t


def saved(t: pd.DataFrame, quantiles: list[float]) -> float | None:
    y, act = t.actual_days.to_numpy(), t.promised_days.to_numpy()
    at = days_at([curve_point(t[f"model_{q}"].to_numpy(), y) for q in quantiles], (y > act).mean())
    return None if at is None else act.mean() - at


def run(d: pd.DataFrame) -> dict:
    d = features(d)
    t = backtest(d, NUM, QUANTILES)
    y = t.actual_days.to_numpy()
    curves = {n: [{"q": q, **curve_point(t[f"{n}_{q}"].to_numpy(), y)} for q in QUANTILES] for n in ("state", "model")}
    curves["olist"] = [{"shift": s, **curve_point(t.promised_days.to_numpy() + s, y)} for s in range(-14, 6)]
    now = curve_point(t.promised_days.to_numpy(), y)
    same = {n: days_at(curves[n], now["late"]) for n in ("state", "model")}
    # Uncertainty: weeks are resampled, because orders of one week share the same traffic.
    wk = t.purchased_at.dt.to_period("W").astype(str).to_numpy()
    groups = [np.flatnonzero(wk == w) for w in np.unique(wk)]
    rng, diff = np.random.default_rng(3), []
    pm, act = {q: t[f"model_{q}"].to_numpy() for q in QUANTILES}, t.promised_days.to_numpy()
    for _ in range(400):
        ix = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        late = (y[ix] > act[ix]).mean()
        at = days_at([curve_point(pm[q][ix], y[ix]) for q in QUANTILES], late)
        if at is not None:
            diff.append(act[ix].mean() - at)
    few = [0.80, 0.85, 0.90, 0.925, 0.95]
    month = t.purchased_at.dt.strftime("%Y-%m")
    no_gap = backtest(d, NUM, few, pd.Timedelta(0))
    checks = {"without_gap": {"saved": saved(no_gap, few), **curve_point(no_gap["model_0.9"].to_numpy(), y)}, "without_handover_date": saved(backtest(d, [c for c in NUM if c != "handover_allowed_days"], few), few), "without_one_month": {m: saved(t[month != m], QUANTILES) for m in sorted(month.unique())}}
    # From 23 May to 10 June 2018 Olist raised its own promises to as much as 39 days (the truckers' strike). Cutting dates in those weeks is easy.
    buffer = t.purchased_at.between("2018-05-23", "2018-06-11", inclusive="left")
    checks["without_olists_strike_buffer"] = saved(t[~buffer], QUANTILES)
    checks["bootstrap_draws_out_of_range"] = 400 - len(diff)
    checks["orders_with_quantile_crossing_before_repair"], checks["largest_crossing_days"] = float(t.crossed.mean()), float(t.crossed_days.max())
    # Used only to show months and states. It is the curve point closest to Olist's late rate, picked with test data.
    q_pick = min(curves["model"], key=lambda p: abs(p["late"] - now["late"]))["q"]
    pick = t[f"model_{q_pick}"].to_numpy()
    by_month = [{"month": k, "orders": len(g), "olist_days": g.promised_days.mean(), "olist_late": (g.actual_days > g.promised_days).mean(), "model_days": g[f"model_{q_pick}"].mean(), "model_late": (g.actual_days > g[f"model_{q_pick}"]).mean()} for k, g in t.groupby(t.purchased_at.dt.strftime("%Y-%m"))]
    st = t.assign(p=pick).groupby("customer_state", observed=True).apply(lambda g: pd.Series({"orders": len(g), "olist_days": g.promised_days.mean(), "olist_late": (g.actual_days > g.promised_days).mean(), "model_days": g.p.mean(), "model_late": (g.actual_days > g.p).mean()}), include_groups=False).reset_index()
    return {"test_orders": len(t), "olist": now, "curves": curves, "days_at_olist_late_rate": same, "days_saved": now["days"] - same["model"], "days_saved_ci": [float(np.quantile(diff, 0.025)), float(np.quantile(diff, 0.975))], 
            "checks": checks, "chosen_quantile": q_pick, "by_month": by_month, "by_state": st[st.orders >= 300].sort_values("orders", ascending=False).to_dict("records"), "asked_vs_got": [{"asked_on_time": p["q"], "got_on_time": 1 - p["late"]} for p in curves["model"]]}


if __name__ == "__main__":
    with connect() as c:
        res = run(frame(c, "SELECT * FROM mart.delivery"))
    write_json("promise", res)
    print(json.dumps({k: v for k, v in res.items() if k not in ("by_state",)}, default=lambda v: round(float(v), 4))[:5000])

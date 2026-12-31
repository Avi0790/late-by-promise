"""python src/policy.py  ->  results/policy.json, config/policy.json, table mart.policy_order

What would each delivery-promise rule have done? src/registry.py lists the rules and their roles.

Settings are chosen on a FREEZE date, 1 March 2018, from outcomes known by then (orders bought 1 Sep 2017 to 14 Jan 2018).
tests/ checks this by changing the future.

Every rule is then scored in rolling months, each forecast made only from what was known on the first of that month:
  all      September 2017 to July 2018. The main view: 49 weeks, calm and disrupted
  early    1 Sep 2017 to 14 Jan 2018. Settings were chosen here, so rules with settings have an advantage
  middle   15 Jan to 28 Feb 2018. Not used for any setting
  final    March to July 2018. After the freeze

None of this is an untouched test. These months had been looked at in earlier versions of the project, and the
extend-only rule was thought of after seeing them. It is a careful look back. Only new orders can confirm it.

Inside each period the rules work as they would in real life:
  every month   the model is fitted again on orders bought at least 45 days earlier
  every Monday  (guarded designs) a monitor compares how many parcels miss their predicted middle date with the weeks before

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
from registry import CANDIDATE, CURRENT, MODEL_ALONE, RECOMMENDED, RULES, STORED

SAFE = [c for c in NUM if c != "handover_allowed_days"]
FREEZE, DEV_START, DEV_END, END = (pd.Timestamp(x) for x in ("2018-03-01", "2017-09-01", "2018-01-15", "2018-08-01"))
FIRST_FIT = pd.Timestamp("2017-05-01")
SEVERE = 7  # more than 7 days after the promise
SHIFTS = [1, 2, 3, 5]  # days added to Olist's date
CAPS = [3, 5, 7, 10, 14]  # most days the model may add
WINDOWS = {"all": ("2017-09-01", "2018-08-01"), "early": ("2017-09-01", "2018-01-15"), "middle": ("2018-01-15", "2018-03-01"), "final": ("2018-03-01", "2018-08-01")}
MIN_STATE = 300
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
    """Both rules on the same orders. Differences are a minus b. `relative_late` is the change in the late rate as a share of b's."""
    y = t.actual_days.to_numpy(float)
    pa, pb = t[a].to_numpy(float), t[b].to_numpy(float)
    la, lb = (y > pa).astype(float), (y > pb).astype(float)
    loss = lambda p: np.maximum(tau * (y - p), (tau - 1) * (y - p))
    e = {"days": pa - pb, "late": la - lb, "severe": (y - pa > SEVERE).astype(float) - (y - pb > SEVERE), "pinball": loss(pa) - loss(pb)}
    out = {k: {"difference": v.mean(), "ci": list(np.quantile([v[i].mean() for i in draws], [0.025, 0.975]))} for k, v in e.items()}
    if lb.any():
        out["relative_late"] = {"difference": la.mean() / lb.mean() - 1, "ci": list(np.quantile([la[i].mean() / lb[i].mean() - 1 for i in draws if lb[i].any()], [0.025, 0.975]))}
    return out


def block_draws(t: pd.DataFrame, weeks: int, n: int = 1000, seed: int = 5):
    """Runs of neighboring weeks are drawn together. If bad weeks come in runs, this gives a wider, fairer range."""
    k = week_of(t.purchased_at).to_numpy()
    g = [np.flatnonzero(k == w) for w in np.unique(k)]
    rng = np.random.default_rng(seed)
    need = int(np.ceil(len(g) / weeks))
    return [np.concatenate([g[(s + j) % len(g)] for s in rng.integers(0, len(g), need) for j in range(weeks)][: len(g)]) for _ in range(n)]


def target_rate(d: pd.DataFrame) -> float:
    """The rule for the target, written before the final test: no worse than Olist itself was. Olist's late rate on
    orders whose outcome was known on the freeze date, rounded to a whole percent."""
    k = known(d, FREEZE)
    k = k[k.purchased_at >= "2017-03-01"]
    return round(float((k.actual_days > k.promised_days).mean()), 2)


def state_shift(d: pd.DataFrame, m: pd.Timestamp, tau: float) -> tuple[float, dict]:
    """Days to add to Olist's own date, by state, from half a year of known outcomes. Never negative."""
    k = known(d, m)
    k = k[k.purchased_at >= m - GAP - pd.Timedelta(days=180)]
    fit = lambda g: max(0.0, np.ceil(smallest_shift(g.actual_days.to_numpy(), g.promised_days.to_numpy(float), tau)))
    return fit(k), {st: fit(g) for st, g in k.groupby("customer_state", observed=True) if len(g) >= 200}


def fewest_days(late_by_days: dict[int, float], target: float) -> tuple[int | None, str]:
    """The fewest added days that reach the target. None, with the reason, if no tried number does: a rule that quietly
    took the largest number would look like a choice when it is a failure."""
    ok = [k for k, late in sorted(late_by_days.items()) if late <= target + 1e-12]
    if ok:
        return ok[0], f"{ok[0]} is the fewest added days with at most {target:.0%} late"
    best = min(late_by_days, key=late_by_days.get)
    return None, f"no eligible number: even {best} added days leave {late_by_days[best]:.1%} late, above {target:.0%}"


def state_median(d: pd.DataFrame, months: pd.DatetimeIndex) -> pd.DataFrame:
    """The middle delivery time of each state in the last half year of known outcomes. A monitor can use it without any model."""
    out = []
    for m in months:
        k = known(d, m)
        k = k[k.purchased_at >= m - GAP - pd.Timedelta(days=180)]
        g = d[(d.purchased_at >= m) & (d.purchased_at < m + pd.offsets.MonthBegin())].copy()
        s = k.groupby("customer_state", observed=True).actual_days
        g["mid"] = g.customer_state.map(s.median()[s.size() >= 50]).astype(float).fillna(k.actual_days.median())
        out.append(g)
    return pd.concat(out)


def pilot_evidence(t: pd.DataFrame, d: pd.DataFrame, tau: float, setting: dict) -> dict:
    """Where does the number of added days come from, and is it needed all year?

    `periods`: the same choice with one period left out. `temporary`: days added only while a weekly alarm is on.
    The alarm uses state medians, no model, and the threshold fixed on the freeze date. The idea of adding days only in
    bad weeks came after the results were known, so it is an option to test, not a finding.
    """
    target = 1 - tau
    late = lambda g: {k: float((g.actual_days > g.olist + k).mean()) for k in (0, *SHIFTS)}  # noqa: E731
    between = lambda a, b: t.purchased_at.between(a, b, inclusive="left")  # noqa: E731
    cuts = {"All eleven months": t, "Before 15 January 2018": window(t, "early"), "15 January to 28 February 2018": window(t, "middle"), "March to July 2018": window(t, "final"), "Without 15 January to 28 February": t[~between(*WINDOWS["middle"])],
            "Without Black Friday (20 November to 3 December 2017)": t[~between("2017-11-20", "2017-12-04")], "Without 12 February to 31 March 2018": t[~between("2018-02-12", "2018-04-01")]}
    periods = []
    for name, g in cuts.items():
        x = late(g)
        n, why = fewest_days({k: x[k] for k in SHIFTS}, target)
        periods.append({"period": name, "orders": len(g), "late": {str(k): v for k, v in x.items()}, "chosen": n, "reason": why})
    w = alarms(monitor(state_median(d, pd.date_range(FIRST_FIT, "2018-07-01", freq="MS")), pd.date_range("2017-05-01", "2018-07-30", freq="W-MON")), setting["threshold"], setting["clean_level"])
    t = t.assign(on=week_of(t.purchased_at).map(w.set_index("monday").alarm).fillna(False).astype(bool))
    rules = []
    for k in (3, 5):
        t["temp"] = t.olist + np.where(t.on, k, 0)
        rules.append({"days_in_alarm": k, **{n: {x: score(window(t, n), "temp", tau)[x] for x in ("promised_days", "late", "severe", "pinball")} for n in WINDOWS}, "against_recommended": paired(t, "temp", RECOMMENDED, tau, week_draws(t))})
    return {"periods": periods, "temporary": {"rules": rules, "share_in_alarm": {n: float(window(t, n).on.mean()) for n in WINDOWS}, "alarm_weeks": [str(v.date()) for v in w[w.alarm].monday]}}


def simple_rules(t: pd.DataFrame, d: pd.DataFrame, tau: float, cap: int) -> pd.DataFrame:
    """Every rule except the guarded designs, for orders that already have forecasts."""
    t = t.copy()
    t["olist"] = t.promised_days.astype(float)
    for k in SHIFTS:
        t[f"olist_plus_{k}"] = t.olist + k
    month, add = t.purchased_at.dt.to_period("M").dt.to_timestamp(), np.zeros(len(t))
    for m in month.unique():
        nat, by = state_shift(d, m, tau)
        i = (month == m).to_numpy()
        add[i] = t.customer_state[i].astype(str).map(by).fillna(nat)
    t["olist_by_state"] = t.olist + add
    t["v1"], t["safe"] = np.ceil(t.v1).clip(1), np.ceil(t.safe).clip(1)
    t["extend_only"] = np.minimum(np.maximum(t.safe, t.olist), t.olist + cap)
    return t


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
    tried["reference"] = [{"rule": k, **{m: score(g, k, tau)[m] for m in ("pinball", "late", "promised_days")}} for k in ("olist", "constant", "state", "route", "v1_model")] + [{"rule": "safe", **{m: score(g.assign(x=np.ceil(g.safe)), "x", tau)[m] for m in ("pinball", "late", "promised_days")}}]
    # The smallest added number of days that met the target, and the cap with the lowest pinball loss.
    shift = [{"days": k, "late": score(g.assign(x=g.promised_days + k), "x", tau)["late"], "pinball": score(g.assign(x=g.promised_days + k), "x", tau)["pinball"]} for k in [0, *SHIFTS]]
    chosen["added_days"], chosen["added_days_reason"] = fewest_days({x["days"]: x["late"] for x in shift if x["days"]}, late)
    up = np.maximum(np.ceil(g.safe), g.promised_days)
    caps = [{"cap": c, **{m: score(g.assign(x=np.minimum(up, g.promised_days + c)), "x", tau)[m] for m in ("pinball", "late", "promised_days")}} for c in CAPS]
    chosen["extension_cap"] = min(caps, key=lambda x: x["pinball"])["cap"]
    tried["added_days"], tried["extension_cap"] = shift, caps
    return {"freeze_date": "2018-03-01", "target_late_rate": late, "chosen_by": "lowest pinball loss on orders bought 2017-09-01 to 2018-01-14", **chosen}, tried


def window(t: pd.DataFrame, name: str) -> pd.DataFrame:
    a, b = WINDOWS[name]
    return t[(t.purchased_at >= a) & (t.purchased_at < b)]


def rule_table(t: pd.DataFrame, tau: float, n: int = 1000) -> list[dict]:
    draws, y, out = week_draws(t, n), t.actual_days.to_numpy(float), []
    states = {s: g for s, g in t.groupby(t.customer_state.astype(str)) if len(g) >= MIN_STATE}
    sdraws = {s: week_draws(g, 400) for s, g in states.items()}
    for key, info in RULES.items():
        p = t[key].to_numpy(float)
        e = {"late": (y > p).astype(float), "severe": (y - p > SEVERE).astype(float), "extra": p - t.olist.to_numpy(float)}
        ci = {k: np.array([v[i].mean() for i in draws]) for k, v in e.items()}
        months = by_month(t, key, tau)
        worst = max(months, key=lambda x: x["late"])
        by_state = []
        for s, g in states.items():
            q = paired(g, key, CURRENT, tau, sdraws[s])["late"]
            by_state.append({"state": s, "orders": len(g), "late": float((g.actual_days > g[key]).mean()), "change": q["difference"], "ci": q["ci"], "extra": float((g[key] - g.olist).mean())})
        out.append({"key": key, "name": info["name"], "role": info["role"], "main": info["main"], **score(t, key, tau), "extra": e["extra"].mean(), **{f"{k}_ci": list(np.quantile(v, [0.025, 0.975])) for k, v in ci.items()},
                    "draws_meeting_target": float((ci["late"] <= 1 - tau + 1e-12).mean()), "worst_month": worst["month"], "worst_month_late": worst["late"], "months": months, "states": by_state, "vs_olist": None if key == CURRENT else paired(t, key, CURRENT, tau, draws)})
    return out


def transitions(t: pd.DataFrame, key: str) -> dict:
    """What a new date changes: the label of an order. The day it arrived is the same in every row of this table."""
    y, a, b = t.actual_days, t.olist, t[key]
    late0, late1, sev0, sev1, e = y > a, y > b, y - a > SEVERE, y - b > SEVERE, b - a
    m = {"on_time_to_on_time": int((~late0 & ~late1).sum()), "on_time_to_late": int((~late0 & late1).sum()), "late_to_on_time": int((late0 & ~late1).sum()), "late_to_late": int((late0 & late1).sum())}
    return {"rule": key, "orders": len(t), "matrix": m, "late_before": int(late0.sum()), "late_after": int(late1.sum()), "severe_before": int(sev0.sum()), "severe_after": int(sev1.sum()), "severe_cleared": int((sev0 & ~sev1).sum()), "severe_new": int((~sev0 & sev1).sum()),
            "extended": (e > 0).mean(), "shortened": (e < 0).mean(), "unchanged": (e == 0).mean(), "original_days": a.mean(), "revised_days": b.mean(), "actual_days": y.mean(), "extra_days": e.mean(), "buffer_before": (a - y).mean(), "buffer_after": (b - y).mean(), "on_time_parcels_given_longer_dates": ((e > 0) & ~late0).mean()}


def regions(t: pd.DataFrame, key: str, tau: float) -> list[dict]:
    """Longer dates by state, and a rule set beforehand for where to try the model."""
    out = []
    for s, g in t.groupby(t.customer_state.astype(str)):
        if len(g) < MIN_STATE:
            continue
        e, q = g[key] - g.olist, paired(g, key, CURRENT, tau, week_draws(g, 500))
        r = {"state": s, "orders": len(g), "weeks": int(week_of(g.purchased_at).nunique()), "late_before": (g.actual_days > g.olist).mean(), "late_after": (g.actual_days > g[key]).mean(), "late_change": q["late"], "severe_change": q["severe"], "median_extension": e.median(), "p90": e.quantile(0.9), "p95": e.quantile(0.95), "over_7": (e > 7).mean(), "over_14": (e > 14).mean(), "mean_extension": e.mean()}
        clear = q["late"]["ci"][1] < 0
        r["advice"] = "withhold" if not clear or len(g) < 1000 else "test" if r["mean_extension"] <= 2 else "test and watch sales"
        r["reason"] = "fewer than 1,000 orders" if len(g) < 1000 else "no clear drop in late orders" if not clear else "clear drop, short extension" if r["mean_extension"] <= 2 else "clear drop, but dates grow by more than 2 days on average"
        out.append(r)
    return sorted(out, key=lambda x: -x["orders"])


def main() -> None:
    with connect() as c:
        d = features(frame(c, "SELECT * FROM mart.delivery_all"))
    settings, tried = develop(d)
    (ROOT / "config").mkdir(exist_ok=True)
    (ROOT / "config/policy.json").write_text(json.dumps(settings, indent=1) + "\n")
    tau, one, two = 1 - settings["target_late_rate"], settings["first"], settings["second"]
    print(settings)
    f = forecasts(d, pd.date_range(FIRST_FIT, "2018-08-01", freq="MS"), tau)
    w = monitor(f, pd.date_range("2017-05-01", "2018-08-27", freq="W-MON"))
    months = pd.date_range("2017-09-01", "2018-08-01", freq="MS")
    base = f[f.purchased_at >= months[0]]
    t = simple_rules(base, d, tau, settings["extension_cap"])
    guard2 = promise(f, months, w, tau, two)
    t["guard_1"], t["guard_2"], t["alarm"] = promise(f, months, w, tau, one).policy, guard2.policy, guard2.alarm
    t["guard_2_off"] = guard2.without_guard
    august, t = t[t.purchased_at >= END], t[t.purchased_at < END]
    tables = {k: rule_table(window(t, k), tau) for k in WINDOWS}
    everything = window(t, "all")
    # The rule for the pilot: the fewest added days that met the target. On the freeze date it chose settings["added_days"].
    # Applied to all eleven months, which is what is known today, it chooses the number the registry has to name.
    late_of = {r["key"]: r["late"] for r in tables["all"]}
    pilot, reason = fewest_days({k: late_of[f"olist_plus_{k}"] for k in SHIFTS}, 1 - tau)
    if pilot is None:
        raise SystemExit(f"No eligible policy. {reason}. Change the target or the tried days, and the registry.")
    assert RECOMMENDED == f"olist_plus_{pilot}", f"the rule chooses {pilot} added days, the registry recommends {RECOMMENDED}"
    draws, last = week_draws(everything), window(t, "final")
    pairs = {}
    for a in (MODEL_ALONE, CANDIDATE, RECOMMENDED):
        pairs[a] = {k: {b: paired(window(t, k), a, b, tau, week_draws(window(t, k), 600)) for b in RULES if b != a} for k in ("all", "early", "final")}
    month = everything.purchased_at.dt.strftime("%Y-%m")
    calm = ~everything.purchased_at.between("2018-02-12", "2018-04-01", inclusive="left") & ~everything.purchased_at.between("2017-11-20", "2017-12-04", inclusive="left")
    sensitivity = {}
    for a, b in ((RECOMMENDED, CURRENT), (CANDIDATE, CURRENT), (CANDIDATE, RECOMMENDED), (MODEL_ALONE, CURRENT), (MODEL_ALONE, RECOMMENDED)):
        point = lambda g: {k: v["difference"] for k, v in paired(g, a, b, tau, [np.arange(len(g))]).items() if k in ("late", "pinball", "days")}  # noqa: B023
        sensitivity[f"{a}/{b}"] = {"without_one_month": {m: point(everything[month != m]) for m in sorted(month.unique())}, "without_disruptions": point(everything[calm]), "one_month_only": {m: point(everything[month == m]) for m in sorted(month.unique())},
                                   "by_block_length": {str(n): {k: paired(everything, a, b, tau, block_draws(everything, n))[k] for k in ("late", "pinball")} for n in (1, 2, 4, 8)}}
    q = [0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99]
    up = np.maximum(everything.safe, everything.olist)
    caps = [{"cap": c_, **{m: score(everything.assign(x=np.minimum(up, everything.olist + (c_ or 999))), "x", tau)[m] for m in ("promised_days", "late", "severe", "pinball")}} for c_ in [*CAPS, None]]
    cross = np.column_stack([last.low, last.mid, last.high])
    fixed = np.sort(cross, axis=1)
    first_alarm = alarms(w, one["threshold"], one["clean_level"]).alarm
    w = alarms(w, two["threshold"], two["clean_level"]).assign(first_alarm=first_alarm)
    march = last.purchased_at < "2018-04-01"
    out = {"settings": settings, "pilot_added_days": pilot, "pilot_evidence": pilot_evidence(everything, d, tau, two), "tried": tried, "windows": {k: {"from": a, "to": b, "orders": len(window(t, k)), "weeks": int(week_of(window(t, k).purchased_at).nunique())} for k, (a, b) in WINDOWS.items()}, "tables": tables, "pairs": pairs, "sensitivity": sensitivity,
           "transitions": {k: [transitions(window(t, k), r) for r in (RECOMMENDED, CANDIDATE, MODEL_ALONE)] for k in ("all", "early", "final")}, "actual_day_percentiles": {str(v): float(everything.actual_days.quantile(v)) for v in q},
           "regions": {r: regions(everything, r, tau) for r in (RECOMMENDED, CANDIDATE, MODEL_ALONE)}, "caps": caps,
           "guard": {"march": {k: score(last[march], k, tau) for k in ("guard_2_off", "guard_2")}, "other": {k: score(last[~march], k, tau) for k in ("guard_2_off", "guard_2")}, "final": paired(last, "guard_2", "guard_2_off", tau, week_draws(last)), "all": paired(everything, "guard_2", "guard_2_off", tau, draws)},
           "august_not_used": {"orders": len(august), **{k: score(august, k, tau) for k in (CURRENT, RECOMMENDED, CANDIDATE)}},
           "interval_10_90": {"asked": 0.8, "got": float(((last.actual_days >= np.floor(fixed[:, 0])) & (last.actual_days <= np.ceil(fixed[:, 2]))).mean()), "orders_with_crossing": float((np.diff(cross, axis=1) < 0).any(axis=1).mean())},
           "monitor": w[w.monday >= "2017-08-01"].assign(monday=lambda x: x.monday.dt.strftime("%Y-%m-%d")).to_dict("records")}
    write_json("policy", out)
    with connect() as c:
        c.execute(f"DROP TABLE IF EXISTS mart.policy_order; CREATE TABLE mart.policy_order (order_id text PRIMARY KEY, {', '.join(k + ' int' for k in STORED)})")
        with c.cursor() as cur, cur.copy("COPY mart.policy_order FROM STDIN") as cp:
            for r in t[["order_id", *STORED]].itertuples(index=False):
                cp.write_row([r[0], *(int(v) for v in r[1:])])
    for k in ("all", "early", "final"):
        print(k, "\n", pd.DataFrame([{x: r[x] for x in ("key", "promised_days", "late", "pinball", "severe", "worst_month_late", "draws_meeting_target")} for r in tables[k]]).round(4).to_string())


if __name__ == "__main__":
    main()

"""python src/customers.py  ->  results/customers.json: reviews, survey timing and repeat purchase."""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.duration.hazard_regression import PHReg
from statsmodels.stats.proportion import confint_proportions_2indep

from db import connect, frame, write_json

LAST_DAY = pd.Timestamp("2018-08-29")  # last day with a normal number of orders


def group_small(s: pd.Series, n: int) -> pd.Series:
    return s.where(s.map(s.value_counts()) >= n, "other")


def reviews(d: pd.DataFrame) -> dict:
    x = d[d.score.notna()].copy()
    x["low"], x["late"], x["v"], x["m"] = (x.score <= 2).astype(int), x.is_late.astype(int), np.log1p(x.goods_value.astype(float)), x.month.astype(str)
    x["st"], x["cat"] = group_small(x.customer_state, 300), group_small(x.category, 1000)
    x["delay"] = pd.cut(x.days_late, [-999, 0, 1, 3, 7, 14, 999], labels=["a_on_time", "b_1", "c_2_3", "d_4_7", "e_8_14", "f_15"]).astype(str)
    control = "C(st) + C(cat) + C(m) + v + items"
    fit = smf.logit(f"low ~ late + {control}", x).fit(disp=0, maxiter=100)
    # The same orders, once as if on time and once as if late: easier to read than an odds ratio.
    p1, p0 = fit.predict(x.assign(late=1)).mean(), fit.predict(x.assign(late=0)).mean()
    dose = smf.logit(f"low ~ C(delay) + {control}", x).fit(disp=0, maxiter=100)
    steps = [{"delay": k, "orders": int((x.delay == k).sum()), "raw": x[x.delay == k].low.mean(), "adjusted": dose.predict(x.assign(delay=k)).mean()} for k in sorted(x.delay.unique())]
    parts = []
    for kind, key in {"Customer state": x.customer_state, "Category": x.category, "Order value": pd.qcut(x.goods_value, 4, labels=["lowest quarter", "second quarter", "third quarter", "highest quarter"]).astype(str)}.items():
        for name, g in x.groupby(key):
            lt = g[g.late == 1]
            if len(lt) >= 100:
                parts.append({"kind": kind, "name": name, "orders": len(g), "late_orders": len(lt), "low_on_time": g[g.late == 0].low.mean(), "low_late": lt.low.mean()})
    answered = (x.answered_at - pd.to_datetime(x.survey_sent_on)).dt.total_seconds() / 86400
    return {"n": len(x), "low_late": x[x.late == 1].low.mean(), "low_on_time": x[x.late == 0].low.mean(), "odds_ratio": np.exp(fit.params["late"]), "or_ci": list(np.exp(fit.conf_int().loc["late"])), "adjusted_low_late": p1, "adjusted_low_on_time": p0, "share_of_low_from_late": x[x.low == 1].late.mean(),
            "delay_steps": steps, "parts": parts, "distribution": [{"score": int(s), "late": float((x[x.late == 1].score == s).mean()), "on_time": float((x[x.late == 0].score == s).mean())} for s in range(1, 6)],
            "coverage": {"with_review_late": d[d.is_late].score.notna().mean(), "with_review_on_time": d[~d.is_late].score.notna().mean(), "median_days_to_answer_late": answered[x.late == 1].median(), "median_days_to_answer_on_time": answered[x.late == 0].median()}}


def survey_timing(d: pd.DataFrame) -> dict:
    """Does a survey that arrives before the parcel get a worse score than one that arrives after it?

    Customers choose when they ANSWER, so comparing answer times mixes in who answers quickly. They do not choose when
    the survey is SENT. Orders 1 to 4 days late got it before or after arrival depending on the platform's schedule,
    so those are compared at the same number of days late, in the same state and month.
    """
    x = d[d.is_late & d.score.notna()].copy()
    sent, arrived, promised = (pd.to_datetime(c) for c in (x.survey_sent_on, x.delivered_at.dt.normalize(), x.promised_on))
    x["order"] = np.select([sent < arrived, sent == arrived], ["before", "same day"], "after")
    x["m"], x["low"] = x.month.astype(str), (x.score <= 2).astype(int)
    near = x[x.days_late.between(1, 4)]

    def gap(t, first, y="score"):
        t = t.assign(first=t.order.isin(first).astype(int))
        f = smf.ols(f"{y} ~ first + C(days_late) + C(customer_state) + C(m)", t).fit(cov_type="HC1")
        return {"gap": f.params["first"], "ci": list(f.conf_int().loc["first"]), "n": len(t)}

    first = near.order != "after"
    by_day = [{"days_late": int(k), "sent_first": bool(f), "score": g.score.mean(), "reviews": len(g)} for (k, f), g in near.groupby(["days_late", first])]
    return {"median_days_after_promise": float((sent - promised).dt.days.median()), "sent_by_arrival_share": (x.order != "after").mean(), "same_day": int((x.order == "same day").sum()), "missing_send_dates": int(d[d.score.notna()].survey_sent_on.isna().sum()), "late_reviews": len(x), **gap(near, ["before", "same day"]),
            "low_score_gap": gap(near, ["before", "same day"], "low"), "if_same_day_counts_as_after": gap(near, ["before"]), "without_same_day": gap(near[near.order != "same day"], ["before"]), "only_2_to_4_days_late": gap(near[near.days_late >= 2], ["before", "same day"]), "by_day": by_day}


def repeat(conn) -> dict:
    """First order = the person's first order of any status in the whole file, including 2016. It has to be a delivered
    one in the analysis table. Repeat = a later order that was not canceled or unavailable."""
    orders = frame(conn, "SELECT c.person_id, o.order_id, o.purchased_at, o.status FROM clean.orders o JOIN clean.customers c USING (customer_id) ORDER BY 1, 3, 2")
    d = frame(conn, "SELECT order_id, person_id, delivered_at, is_late::int AS late, customer_state, month::text AS m, ln(goods_value + 1) AS v, purchased_at FROM mart.delivery")
    first = orders.drop_duplicates("person_id")
    f = d.merge(first[["order_id"]], on="order_id")
    f["st"], f["v"] = group_small(f.customer_state, 1000), f.v.astype(float)
    good = orders[~orders.status.isin(["canceled", "unavailable"])]

    def back(t, o, days, start="delivered_at"):
        j = t[["person_id", "order_id", start]].merge(o, on="person_id", suffixes=("", "_next"))
        j = j[(j.order_id != j.order_id_next)]
        nxt = j[(j[f"purchased_at{'_next' if start == 'purchased_at' else ''}"] > j[start])]
        col = f"purchased_at{'_next' if start == 'purchased_at' else ''}"
        return set(nxt[nxt[col] <= nxt[start] + pd.Timedelta(days=days)].person_id)

    def compare(days, o, start="delivered_at", model=True):
        t = f[f[start] < LAST_DAY - pd.Timedelta(days=days)].copy()
        t["back"] = t.person_id.isin(back(t, o, days, start)).astype(int)
        a, b = t[t.late == 1].back, t[t.late == 0].back
        r = {"days": days, "late": a.mean(), "on_time": b.mean(), "n_late": len(a), "n_on_time": len(b), "difference_ci": list(confint_proportions_2indep(a.sum(), len(a), b.sum(), len(b), method="newcomb"))}
        if model:
            m = smf.logit("back ~ late + C(st) + C(m) + v", t).fit(disp=0, maxiter=200)
            r |= {"odds_ratio": np.exp(m.params["late"]), "or_ci": list(np.exp(m.conf_int().loc["late"])), "p_value": m.pvalues["late"]}
        return r

    main_ = compare(180, good)
    nxt = f[["person_id", "order_id", "delivered_at"]].merge(good, on="person_id", suffixes=("", "_next"))
    nxt = nxt[(nxt.order_id != nxt.order_id_next) & (nxt.purchased_at > nxt.delivered_at)].groupby("person_id").purchased_at.min()
    s = f[f.delivered_at < LAST_DAY].copy()
    s["next"] = s.person_id.map(nxt)
    s["event"] = (s.next.notna() & (s.next <= LAST_DAY)).astype(int)
    s["time"] = ((s.next.where(s.event == 1, LAST_DAY) - s.delivered_at).dt.total_seconds() / 86400).clip(lower=0.01)
    x = pd.get_dummies(s[["late", "v", "st", "m"]], columns=["st", "m"], drop_first=True, dtype=float)
    cox = PHReg(s.time.to_numpy(), x.to_numpy(float), status=s.event.to_numpy(), ties="breslow").fit()
    lo, hi = cox.conf_int()[0]
    return {**main_, "first_orders": len(f), "sensitivity": {"counting_canceled_orders_too": compare(180, orders), "from_purchase_instead_of_delivery": compare(180, good, "purchased_at"), "within_90_days": compare(90, good), "within_270_days": compare(270, good)},
            "survival": {"people": len(s), "came_back": int(s.event.sum()), "hazard_ratio": np.exp(cox.params[0]), "ci": [np.exp(lo), np.exp(hi)], "p_value": cox.pvalues[0]}, "not_first_after_all": len(d) - len(f)}


def main() -> None:
    with connect() as c:
        d = frame(c, "SELECT * FROM mart.delivery")
        d["is_late"] = d.is_late.astype(bool)
        out = {"reviews": reviews(d), "survey_timing": survey_timing(d), "repeat": repeat(c)}
    write_json("customers", out)
    print({k: v for k, v in out["reviews"].items() if k != "parts"}, out["survey_timing"], out["repeat"], sep="\n\n")


if __name__ == "__main__":
    main()

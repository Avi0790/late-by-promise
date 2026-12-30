"""python src/findings.py  ->  results/findings.json: all SQL results plus the tests that need more than SQL."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.proportion import confint_proportions_2indep

from db import ROOT, connect, frame


def survey_timing(d) -> dict:
    """Does a survey that arrives before the parcel get a worse score than one that arrives after it?

    Customers choose when they ANSWER, so comparing answer times mixes in who answers quickly. They do not choose when
    the survey is SENT. Orders 1 to 4 days late got it before or after arrival depending on the platform's schedule,
    so those are compared at the same number of days late, in the same state and month.
    """
    x = d[d.is_late & d.score.notna()].copy()
    sent, arrived, promised = (pd.to_datetime(c) for c in (x.survey_sent_on, x.delivered_at.dt.normalize(), x.promised_on))
    x["sent_first"] = (sent <= arrived).astype(int)
    x["m"] = x.month.astype(str)
    near = x[x.days_late.between(1, 4)]
    fit = smf.ols("score ~ sent_first + C(days_late) + C(customer_state) + C(m)", near).fit(cov_type="HC1")
    by_day = [{"days_late": int(k), "sent_first": bool(f), "score": g.score.mean(), "reviews": len(g)} for (k, f), g in near.groupby(["days_late", "sent_first"])]
    answered = x[x.reviewed_before_arrival.astype(bool)].score.mean() - x[~x.reviewed_before_arrival.astype(bool)].score.mean()
    return {"median_days_after_promise": float((sent - promised).dt.days.median()), "sent_by_arrival_share": x.sent_first.mean(), "late_reviews": len(x), "gap": fit.params["sent_first"], "ci": list(fit.conf_int().loc["sent_first"]), "n": len(near), "by_day": by_day, "gap_by_answer_time_not_used": answered}


def late_and_score(d) -> dict:
    x = d[d.score.notna()].copy()
    x["late"], x["low"], x["log_value"] = x.is_late.astype(int), (x.score <= 2).astype(int), np.log(x.goods_value + 1)
    top = x.category.value_counts().index[:20]
    x["cat"] = x.category.where(x.category.isin(top), "other")
    x["m"] = x.month.astype(str)
    m = smf.logit("low ~ late + C(customer_state) + C(cat) + C(m) + log_value + items", x).fit(disp=0, maxiter=100)
    ci = np.exp(m.conf_int().loc["late"])
    g = x.groupby("late").low.mean()
    return {"low_score_late": g[1], "low_score_on_time": g[0], "odds_ratio": np.exp(m.params["late"]), "ci": list(ci), "n": len(x), "share_of_low_scores_from_late": x[x.low == 1].late.mean()}


def repeat(conn) -> dict:
    x = frame(conn, """WITH f AS (SELECT DISTINCT ON (person_id) person_id, delivered_at, is_late, customer_state, month, goods_value FROM mart.delivery ORDER BY person_id, purchased_at, order_id),
        r AS (SELECT DISTINCT f.person_id FROM f JOIN clean.customers c USING (person_id) JOIN clean.orders o USING (customer_id) WHERE o.purchased_at > f.delivered_at AND o.purchased_at <= f.delivered_at + interval '180 days')
        SELECT f.is_late::int AS late, customer_state AS state, month::text AS m, ln(goods_value + 1) AS v, (r.person_id IS NOT NULL)::int AS back FROM f LEFT JOIN r USING (person_id) WHERE f.delivered_at < '2018-03-01'""")
    small = x.state.value_counts()
    x["state"] = x.state.where(x.state.map(small) >= 300, "other")
    a, b = x[x.late == 1].back, x[x.late == 0].back
    lo, hi = confint_proportions_2indep(a.sum(), len(a), b.sum(), len(b), method="newcomb")
    m = smf.logit("back ~ late + C(state) + C(m) + v", x.astype({"v": float})).fit(disp=0, maxiter=100)
    ci = np.exp(m.conf_int().loc["late"])
    return {"late": a.mean(), "on_time": b.mean(), "difference": a.mean() - b.mean(), "ci": [lo, hi], "n_late": len(a), "n_on_time": len(b), "odds_ratio": np.exp(m.params["late"]), "or_ci": list(ci), "p_value": m.pvalues["late"]}


def sellers(d) -> dict:
    """Late handover by seller. Small sellers have extreme rates by chance, so each rate is pulled to the mean
    by the amount the data supports (beta-binomial, fitted by maximum likelihood)."""
    from scipy.optimize import minimize

    x = d[(d.sellers == 1) & d.seller_missed_limit.notna()].groupby("seller_id").agg(n=("order_id", "size"), k=("seller_missed_limit", "sum"), late=("is_late", "sum")).astype(int)
    fit = minimize(lambda t: -stats.betabinom.logpmf(x.k, x.n, *np.exp(t)).sum(), [0.0, 2.0], method="Nelder-Mead")
    a, b = np.exp(fit.x)
    x["raw"], x["rate"], x["low"] = x.k / x.n, (a + x.k) / (a + b + x.n), stats.beta.ppf(0.05, a + x.k, b + x.n - x.k)
    mean = x.k.sum() / x.n.sum()
    flagged = x[x.low > 2 * mean].sort_values("k", ascending=False)
    naive = x[x.raw > 2 * mean]
    return {"sellers": len(x), "mean_rate": mean, "prior": [a, b], "flagged": len(flagged), "flagged_orders_share": flagged.n.sum() / x.n.sum(), "flagged_missed_share": flagged.k.sum() / x.k.sum(), "naive_flagged": len(naive), "naive_under_5_orders": int((naive.n < 5).sum()),
            "top": [{"seller": i[:8], **r} for i, r in flagged.head(12)[["n", "k", "raw", "rate", "late"]].to_dict("index").items()]}


def main() -> None:
    with connect() as conn:
        d = frame(conn, "SELECT * FROM mart.delivery")
        d["is_late"] = d.is_late.astype(bool)
        out = {"sql": {}, "orders": len(d), "late_rate": d.is_late.mean(), "avg_promised": d.promised_days.mean(), "avg_actual": d.actual_days.mean(), "people": int(d.person_id.nunique()),
               "survey_timing": survey_timing(d), "late_and_score": late_and_score(d), "repeat": repeat(conn), "sellers": sellers(d)}
        for f in sorted((ROOT / "sql/analyses").glob("*.sql")):
            t = f.read_text()
            head = [line[3:].split(": ", 1)[1] for line in t.splitlines()[:2]]
            out["sql"][f.stem] = {"question": head[0], "limit": head[1], "rows": frame(conn, t).to_dict("records")}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/findings.json").write_text(json.dumps(out, indent=1, default=lambda v: v.item() if hasattr(v, "item") else str(v)) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "sql"}, indent=0, default=lambda v: v.item() if hasattr(v, "item") else str(v))[:4500])


if __name__ == "__main__":
    main()

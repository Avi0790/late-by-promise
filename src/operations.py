"""python src/operations.py  ->  results/operations.json: the 2018 slowdown, regions and routes, sellers."""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from scipy.optimize import minimize

from db import connect, frame, write_json
from policy import week_draws, week_of

MIN_REGION, MIN_ROUTE = 300, 200
BEFORE, SLOW = ("2018-01-01", "2018-02-05"), ("2018-02-12", "2018-04-01")


def rate_ci(g: pd.DataFrame, col: str = "is_late", n: int = 400) -> list[float]:
    v = g[col].to_numpy(float)
    return list(np.quantile([v[i].mean() for i in week_draws(g, n)], [0.025, 0.975]))


def like_before(a: pd.DataFrame, b: pd.DataFrame, col: str) -> pd.Series:
    rank = b.groupby("customer_state")[col].rank(pct=True, method="average")
    out = b[col].astype(float).copy()
    for st, g in b.groupby("customer_state"):
        ref = a[a.customer_state == st][col]
        if len(ref) >= 30:
            out[g.index] = np.quantile(ref, rank[g.index].clip(0, 1), method="nearest")
    return out


def slowdown(d: pd.DataFrame) -> dict:
    a, b = (d[(d.purchased_at >= x) & (d.purchased_at < y)] for x, y in (BEFORE, SLOW))
    means = lambda g: {"orders": len(g), "late": g.is_late.mean(), "promised": g.promised_days.mean(), "actual": g.actual_days.mean(), "handling": g.handling_days.mean(), "transit": g.transit_days.mean(), "missed_handover": g.seller_missed_limit.astype(float).mean(),
                       "weekly_orders": len(g) / week_of(g.purchased_at).nunique(), "freight": g.freight.mean(), "weight_kg": g.weight_g.mean() / 1000, "distance_km": g.distance_km.mean(), "same_state": (g.customer_state == g.seller_state).mean()}
    # Two questions about the slow orders: what if parcels had moved as before, and what if promises had been as long as before?
    # Each order keeps its rank within its state and gets the value at that rank in the earlier period, so the long tail counts too.
    faster, longer = like_before(a, b, "actual_days"), like_before(a, b, "promised_days")
    groups = []
    tests = {"Customer state": "customer_state", "Route type": np.where(d.customer_state == d.seller_state, "Same state", "Between states"), "Seller state": "seller_state", "Weight": pd.cut(d.weight_g / 1000, [-1, 0.5, 2, 10, 1000], labels=["up to 0.5 kg", "0.5 to 2 kg", "2 to 10 kg", "over 10 kg"]).astype(str), "Category": "category"}
    for kind, key in tests.items():
        k = d[key] if isinstance(key, str) else pd.Series(key, index=d.index)
        for name, n in k[b.index].value_counts().items():
            x, y = a[k[a.index] == name], b[k[b.index] == name]
            if len(x) >= 100 and n >= MIN_REGION:
                groups.append({"kind": kind, "name": name, "orders": len(y), "late_before": x.is_late.mean(), "late_slow": y.is_late.mean(), "transit_before": x.transit_days.mean(), "transit_slow": y.transit_days.mean(), "share_of_late": y.is_late.sum() / b.is_late.sum(), "share_of_orders": len(y) / len(b)})
    due = pd.to_datetime(d.promised_on)
    share = lambda x, y: {"orders": int(due.between(x, y).sum()), "late": d.is_late[due.between(x, y)].mean()}
    w = d[d.purchased_at >= "2017-08-28"].assign(week=lambda x: week_of(x.purchased_at)).groupby("week")
    weekly = w.agg(orders=("order_id", "size"), late=("is_late", "mean"), promised=("promised_days", "mean"), actual=("actual_days", "mean"), handling=("handling_days", "mean"), transit=("transit_days", "mean"), missed=("seller_missed_limit", lambda v: v.astype(float).mean())).reset_index()
    weekly["week"] = weekly.week.dt.strftime("%Y-%m-%d")
    return {"before": means(a), "slow": means(b), "late_if_parcels_moved_as_before": (faster > b.promised_days).mean(), "late_if_promises_as_long_as_before": (b.actual_days > longer).mean(), "groups": groups,
            "by_promised_date": {"january": share("2018-01-08", "2018-02-04"), "five_weeks_before_strike": share("2018-02-05", "2018-03-11"), "four_weeks_from_strike": share("2018-03-12", "2018-04-08")}, "weekly": weekly.to_dict("records"),
            "weekly_by_promised_date": [{"week": k.strftime("%Y-%m-%d"), "orders": len(g), "late": g.is_late.mean()} for k, g in d.assign(due=week_of(due))[due.between("2017-10-02", "2018-07-29")].groupby("due")]}


def shrink(k: np.ndarray, n: np.ndarray) -> tuple[float, float]:
    """Beta prior fitted by maximum likelihood. Small groups are pulled toward the average, large ones hardly at all."""
    fit = minimize(lambda t: -stats.betabinom.logpmf(k, n, *np.exp(t)).sum(), [0.0, 2.0], method="Nelder-Mead")
    return tuple(np.exp(fit.x))


def regions(d: pd.DataFrame) -> dict:
    states = [{"state": s, "orders": len(g), "enough": len(g) >= MIN_REGION, "late": g.is_late.mean(), "ci": rate_ci(g) if len(g) >= MIN_REGION else [None, None], "promised": g.promised_days.mean(), "actual": g.actual_days.mean(), "transit": g.transit_days.mean(), "distance_km": g.distance_km.mean(), "share_of_late": g.is_late.sum() / d.is_late.sum(), "share_of_orders": len(g) / len(d)} for s, g in d.groupby("customer_state")]
    r = d.groupby(["seller_state", "customer_state"]).agg(orders=("order_id", "size"), late=("is_late", "sum"), promised=("promised_days", "mean"), actual=("actual_days", "mean")).reset_index()
    a, b = shrink(r.late.to_numpy(), r.orders.to_numpy())
    r["rate"], r["low"], r["high"] = (a + r.late) / (a + b + r.orders), stats.beta.ppf(0.025, a + r.late, b + r.orders - r.late), stats.beta.ppf(0.975, a + r.late, b + r.orders - r.late)
    big = r[r.orders >= MIN_ROUTE].assign(raw=lambda x: x.late / x.orders).sort_values(["late", "seller_state", "customer_state"], ascending=[False, True, True])
    top = d.groupby(["seller_state", "customer_state"]).is_late.sum().sort_values(ascending=False, kind="stable")
    band = pd.cut(d.distance_km, [-1, 100, 300, 600, 1000, 2000, 5000], labels=["under 100 km", "100 to 300", "300 to 600", "600 to 1,000", "1,000 to 2,000", "over 2,000 km"])
    line = lambda n, g: {"name": n, "orders": len(g), "late": g.is_late.mean(), "ci": rate_ci(g), "promised": g.promised_days.mean(), "actual": g.actual_days.mean()}
    return {"states": sorted(states, key=lambda x: (-x["orders"], x["state"])), "routes": big.to_dict("records"), "routes_total": len(r), "top10_routes_share_of_late": top.head(10).sum() / top.sum(), "top10_routes_share_of_orders": d.groupby(["seller_state", "customer_state"]).size().loc[top.head(10).index].sum() / len(d),
            "distance": [line(n, g) for n, g in d.groupby(band, observed=True)], "route_type": [line(n, g) for n, g in d.groupby(np.where(d.customer_state == d.seller_state, "Same state", "Between states"))]}


def seller_rates(x: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """One row per seller. `flag`: at least 95% sure that the true rate of late handovers is over twice the average."""
    g = x.groupby("sole_seller_id").agg(n=("order_id", "size"), missed=("seller_missed_limit", "sum"), late=("is_late", "sum"), late_after_timely=("delay_pattern", lambda v: (v == "late after timely handover").sum()), state=("seller_state", "first")).astype({"missed": int, "late": int})
    a, b = shrink(g.missed.to_numpy(), g.n.to_numpy())
    g["raw"], g["rate"], g["low"], g["high"] = g.missed / g.n, (a + g.missed) / (a + b + g.n), stats.beta.ppf(0.025, a + g.missed, b + g.n - g.missed), stats.beta.ppf(0.975, a + g.missed, b + g.n - g.missed)
    mean = g.missed.sum() / g.n.sum()
    g["flag"] = stats.beta.ppf(0.05, a + g.missed, b + g.n - g.missed) > 2 * mean
    return g, mean


def sellers(d: pd.DataFrame) -> dict:
    x = d[(d.sellers == 1) & d.seller_missed_limit.notna()].copy()
    x["seller_missed_limit"] = x.seller_missed_limit.astype(bool)
    g, mean = seller_rates(x)
    f, naive = g[g.flag], g[g.raw > 2 * mean]
    cut = pd.Timestamp("2018-03-01")
    past, past_mean = seller_rates(x[x.handed_over_at < cut])
    later = x[x.purchased_at >= cut].groupby("sole_seller_id").agg(n=("order_id", "size"), missed=("seller_missed_limit", "sum"))
    j = past.join(later, rsuffix="_later", how="inner")
    group = lambda v: {"sellers": len(v), "orders": int(v.n_later.sum()), "past_rate": v.missed.sum() / v.n.sum(), "later_rate": v.missed_later.sum() / v.n_later.sum()}
    raw_top = j[(j.raw > 2 * past_mean) & ~j.flag]
    h1, _ = seller_rates(x[(x.purchased_at >= "2017-09-01") & (x.purchased_at < "2018-01-01")])
    h2, _ = seller_rates(x[(x.purchased_at >= "2018-01-01") & (x.purchased_at < "2018-05-01")])
    both = h1[h1.n >= 20].join(h2[h2.n >= 20], rsuffix="2", how="inner")
    show = g[g.n >= 30].rename_axis("id").sort_values(["missed", "id"], ascending=[False, True])  # the ID settles ties
    months = sorted(x.month.astype(str).str[:7].unique())
    m = x[x.sole_seller_id.isin(show.index)].assign(m=x.month.astype(str).str[:7]).groupby(["sole_seller_id", "m"]).agg(n=("order_id", "size"), k=("seller_missed_limit", "sum"))
    listing = []
    for i, r in show.iterrows():
        s = m.loc[i]
        listing.append({"id": i[:8], "state": r.state, "n": int(r.n), "missed": int(r.missed), "raw": r.raw, "rate": r.rate, "low": r.low, "high": r.high, "late": int(r.late), "late_after_timely": int(r.late_after_timely), "flag": bool(r.flag), "flag_before_march": bool(past.flag.get(i, False)),
                        "months": [[months.index(k), int(v.n), int(v.k)] for k, v in s.iterrows()]})
    alltype = d.assign(miss=lambda v: v.handed_over_at > v.handover_limit_at)
    return {"sellers": len(g), "orders": len(x), "mean_rate": mean, "flagged": len(f), "flagged_orders_share": f.n.sum() / g.n.sum(), "flagged_missed_share": f.missed.sum() / g.missed.sum(), "naive_flagged": len(naive), "naive_under_5_orders": int((naive.n < 5).sum()),
            "forward_check": {"flagged_before_march": int(past.flag.sum()), "still_selling": group(j[j.flag]), "others": group(j[~j.flag]), "raw_rate_only": group(raw_top), "stayed_above_average": float((j[j.flag].missed_later / j[j.flag].n_later > later.missed.sum() / later.n.sum()).mean()), "later_average": later.missed.sum() / later.n.sum()},
            "stability": {"sellers_compared": len(both), "rank_correlation": stats.spearmanr(both.rate, both.rate2).statistic, "flagged_first": int(both.flag.sum()), "flagged_second": int(both.flag2.sum()), "flagged_both": int((both.flag & both.flag2).sum())},
            "all_orders_check": {"miss_rate_single_seller": mean, "miss_rate_all_orders": alltype[alltype.handed_over_at.notna()].miss.mean(), "late_rate_single_seller": d[d.sellers == 1].is_late.mean(), "late_rate_all": d.is_late.mean(), "late_rate_multi": d[d.sellers > 1].is_late.mean(), "multi_orders": int((d.sellers > 1).sum())},
            "months": months, "listing": listing}


def limit_and_promise(d: pd.DataFrame) -> dict:
    """Does the seller's shipping limit carry part of Olist's own promise? If so it may not exist yet at checkout."""
    x = d[d.sellers == 1].assign(allowed=lambda v: (v.handover_limit_at - v.purchased_at).dt.total_seconds() / 86400, m=lambda v: v.month.astype(str))
    a, b = smf.ols("promised_days ~ C(customer_state) + C(seller_state) + C(m)", x).fit(), smf.ols("promised_days ~ C(customer_state) + C(seller_state) + C(m) + allowed", x).fit()
    return {"orders": len(x), "days_per_day": b.params["allowed"], "r2_without": a.rsquared, "r2_with": b.rsquared}


def main() -> None:
    with connect() as c:
        d = frame(c, "SELECT * FROM mart.delivery")
    d["is_late"] = d.is_late.astype(bool)
    out = {"slowdown": slowdown(d), "regions": regions(d), "sellers": sellers(d), "limit_and_promise": limit_and_promise(d)}
    write_json("operations", out)
    s = out["slowdown"]
    print(s["before"], s["slow"], s["late_if_parcels_moved_as_before"], s["late_if_promises_as_long_as_before"], s["by_promised_date"], sep="\n")
    print(pd.DataFrame(s["groups"]).query("kind!='Category'").round(3).to_string())
    print(pd.DataFrame(out["regions"]["distance"]).to_string(), out["regions"]["route_type"], out["regions"]["top10_routes_share_of_late"], out["regions"]["top10_routes_share_of_orders"])
    print({k: v for k, v in out["sellers"].items() if k not in ("listing", "months")}, len(out["sellers"]["listing"]))


if __name__ == "__main__":
    main()

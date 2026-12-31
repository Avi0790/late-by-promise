"""Business scenario arithmetic. Every money input is an assumption typed in by the user: the data has no costs.

site/index.html holds the same formulas in JavaScript. A test runs both on the same inputs and compares them.
"""

from __future__ import annotations

DEFAULTS = {"orders_per_month": 6500, "baseline_late": 0.0, "policy_late": 0.0, "support_cost": 12.0, "compensation_cost": 8.0, "other_cost": 5.0, "total_cost_override": None, "implementation_cost": 60000.0, "running_cost_per_month": 2500.0, "adoption": 0.8, "conversion_gain_per_month": 0.0}
SCENARIOS = {"conservative": {"effect": 0.5, "cost": 0.7}, "base": {"effect": 1.0, "cost": 1.0}, "optimistic": {"effect": 1.2, "cost": 1.3}}


def scenario(x: dict, effect: float = 1.0, cost: float = 1.0) -> dict:
    """`effect` scales the drop in the late rate, `cost` scales the cost of one late order.

    The cost of a late order is EITHER one total OR the sum of its parts, never both, so nothing is counted twice.
    """
    parts = x["support_cost"] + x["compensation_cost"] + x["other_cost"]
    per_late = (x["total_cost_override"] if x["total_cost_override"] is not None else parts) * cost
    covered = x["orders_per_month"] * 12 * x["adoption"]
    avoided = covered * (x["baseline_late"] - x["policy_late"]) * effect
    savings = avoided * per_late
    gross = savings + x["conversion_gain_per_month"] * 12
    running = x["running_cost_per_month"] * 12
    net = gross - running
    first_year = net - x["implementation_cost"]
    spent = x["implementation_cost"] + running
    return {"late_orders_avoided": avoided, "cost_per_late_order": per_late, "avoided_cost": savings, "gross_benefit": gross, "running_cost": running, "net_annual_benefit": net, "first_year_result": first_year,
            "roi": first_year / spent if spent > 0 else None, "payback_months": x["implementation_cost"] / (net / 12) if net > 0 else None,
            "break_even_cost_per_late_order": (spent - x["conversion_gain_per_month"] * 12) / avoided if avoided > 0 else None}


def sensitivity(x: dict, by: float = 0.25) -> list[dict]:
    """First-year result when one input moves by a quarter and the others stay."""
    out = []
    for k in ("orders_per_month", "effect", "cost", "adoption", "implementation_cost", "running_cost_per_month"):
        r = []
        for m in (1 - by, 1 + by):
            r.append(scenario(x, **{k: m})["first_year_result"] if k in ("effect", "cost") else scenario({**x, k: min(1.0, x[k] * m) if k == "adoption" else x[k] * m})["first_year_result"])
        out.append({"input": k, "low": min(r), "high": max(r)})
    return sorted(out, key=lambda v: v["low"] - v["high"])

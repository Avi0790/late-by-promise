"""Business scenario arithmetic. Every money input is an assumption typed in by the user: the data has no costs.

A changed date moves an order from "late" to "on time" on paper. The parcel arrives on the same day. So only a part of
these orders can be expected to save a support call or a refund: that part is `realization`.

site/index.html holds the same formulas in JavaScript. A test runs both on the same inputs and compares them.
"""

from __future__ import annotations

DEFAULTS = {"orders_per_month": 6500, "baseline_late": 0.0, "policy_late": 0.0, "support_cost": 12.0, "compensation_cost": 8.0, "other_cost": 5.0, "total_cost_override": None, "realization": 0.5, "implementation_cost": 3000.0, "running_cost_per_month": 0.0, "adoption": 1.0, "sales_change": 0.0, "margin_per_order": 20.0}
SCENARIOS = {"conservative": {"effect": 0.5, "cost": 0.7}, "base": {"effect": 1.0, "cost": 1.0}, "optimistic": {"effect": 1.2, "cost": 1.3}}


def div(a: float, b: float) -> float | None:
    return a / b if b > 0 else None


def scenario(x: dict, effect: float = 1.0, cost: float = 1.0) -> dict:
    """`effect` scales the drop in the late rate, `cost` scales the cost of one missed promise.

    That cost is EITHER one total OR the sum of its parts, never both. `sales_change` is a share of covered orders,
    negative when longer dates put buyers off, and is valued at `margin_per_order`.
    """
    parts = x["support_cost"] + x["compensation_cost"] + x["other_cost"]
    per_late = (x["total_cost_override"] if x["total_cost_override"] is not None else parts) * cost
    covered = x["orders_per_month"] * 12 * x["adoption"]
    drop = (x["baseline_late"] - x["policy_late"]) * effect
    relabeled = covered * drop
    saving_orders = relabeled * x["realization"]
    avoided = saving_orders * per_late
    sales = covered * x["sales_change"] * x["margin_per_order"]
    running = x["running_cost_per_month"] * 12
    net = avoided + sales - running
    first = net - x["implementation_cost"]
    spent = x["implementation_cost"] + running
    per_order = drop * x["realization"] * per_late + x["sales_change"] * x["margin_per_order"]  # gain per covered order before fixed costs
    adoption = div(spent, x["orders_per_month"] * 12 * per_order)
    return {"relabeled_orders": relabeled, "orders_with_saving": saving_orders, "cost_per_late_order": per_late, "avoided_cost": avoided, "sales_effect": sales, "running_cost": running, "net_annual_benefit": net, "first_year_result": first,
            "roi": first / spent if spent > 0 else None, "payback_months": x["implementation_cost"] / (net / 12) if net > 0 else None,
            "break_even_cost_per_late_order": div(max(0.0, spent - sales), saving_orders), "break_even_orders_per_month": div(spent, 12 * x["adoption"] * per_order), "break_even_adoption": adoption if adoption is not None and adoption <= 1 else None,
            "break_even_sales_change": -div(avoided - spent, covered * x["margin_per_order"]) if covered * x["margin_per_order"] > 0 else None}


def sensitivity(x: dict, by: float = 0.25) -> list[dict]:
    """First-year result when one input moves by a quarter and the others stay."""
    out = []
    for k in ("orders_per_month", "effect", "cost", "realization", "implementation_cost", "running_cost_per_month"):
        r = [scenario(x, **{k: m})["first_year_result"] if k in ("effect", "cost") else scenario({**x, k: min(1.0, x[k] * m) if k == "realization" else x[k] * m})["first_year_result"] for m in (1 - by, 1 + by)]
        out.append({"input": k, "low": min(r), "high": max(r)})
    return sorted(out, key=lambda v: v["low"] - v["high"])


def grid(x: dict, costs: list[float], sales: list[float]) -> list[list[float]]:
    """First-year result for each cost per missed promise (columns) and change in sales (rows)."""
    return [[scenario({**x, "total_cost_override": c, "sales_change": s})["first_year_result"] for c in costs] for s in sales]

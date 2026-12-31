"""The decision center: which rules meet a manager's limits, and which are beaten on both counts?

There is no combined score. A rule passes every limit or it does not, and the reasons are listed. Among those that
pass, one stated priority decides. site/index.html has the same logic in JavaScript; a test compares the two.
"""

from __future__ import annotations

from registry import RULES

DEFAULTS = {"window": "all", "max_late": 0.06, "max_extra": 5.0, "max_severe": 0.04, "max_state_increase": 0.0, "min_orders": 300, "max_cost": 100000.0, "confidence": "point", "priority": "cost"}
PRIORITIES = {"cost": ("first_year_cost", "extra", "late"), "days": ("extra", "first_year_cost", "late"), "late": ("late", "extra", "first_year_cost")}


def facts_for(row: dict, min_orders: int) -> dict:
    info = RULES[row["key"]]
    states = [s for s in row["states"] if s["orders"] >= min_orders]
    return {"key": row["key"], "orders": row["orders"], "days": row["promised_days"], "extra": row["extra"], "late": row["late"], "severe": row["severe"], "late_high": row["late_ci"][1], "severe_high": row["severe_ci"][1], "first_year_cost": info["build_cost"] + 12 * info["running_cost"], "checkout_safe": info["checkout_safe"], "states": states}


def evaluate(table: list[dict], x: dict) -> list[dict]:
    out, sure = [], x["confidence"] == "range"
    for row in table:
        f = facts_for(row, x["min_orders"])
        why = []
        if not f["checkout_safe"]:
            why.append("checkout")
        if f["orders"] < x["min_orders"]:
            why.append("orders")
        if (f["late_high"] if sure else f["late"]) > x["max_late"] + 1e-9:
            why.append("late")
        if (f["severe_high"] if sure else f["severe"]) > x["max_severe"] + 1e-9:
            why.append("severe")
        if f["extra"] > x["max_extra"] + 1e-9:
            why.append("extra")
        worse = [s["state"] for s in f["states"] if (s["ci"][1] if sure else s["change"]) > x["max_state_increase"] + 1e-9]
        if worse:
            why.append("states")
        if f["first_year_cost"] > x["max_cost"]:
            why.append("cost")
        out.append({**f, "why": why, "worse_states": worse, "eligible": not why})
    return out


def choose(results: list[dict], priority: str) -> str | None:
    ok = [r for r in results if r["eligible"] and r["key"] != "olist"] or [r for r in results if r["eligible"]]
    return min(ok, key=lambda r: tuple(r[k] for k in PRIORITIES[priority]))["key"] if ok else None


def frontier(table: list[dict]) -> dict[str, str | None]:
    """For every rule: None if nothing beats it, else a rule with no more days AND no more late orders (and less of one)."""
    out = {}
    for a in table:
        better = [b for b in table if b["promised_days"] <= a["promised_days"] and b["late"] <= a["late"] and (b["promised_days"] < a["promised_days"] or b["late"] < a["late"])]
        out[a["key"]] = min(better, key=lambda b: (b["late"], b["promised_days"]))["key"] if better else None
    return out

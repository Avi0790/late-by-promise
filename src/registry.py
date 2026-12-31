"""The one place that says which delivery-promise rules exist and what each is for.

Every script, document, page and test reads the roles from here. To change the recommendation, change `role` here and
nothing else. tests/test_registry.py fails if a document names another rule as recommended.

Costs are ASSUMPTIONS for the simulator and the decision center, in BRL. The data has no costs.
"""

ROLES = {
    "current": "What customers saw",
    "recommended": "Recommended for a pilot",
    "model_candidate": "Runs unseen, next to the pilot",
    "model_alone": "Checkout-safe model on its own",
    "benchmark": "Version 1, kept for comparison",
    "experimental": "Tried, not recommended",
    "baseline": "Simple comparison",
}
EFFORT = {  # build cost, monthly running cost
    "none": (0, 0),
    "one setting": (3000, 0),
    "small table": (10000, 300),
    "model": (60000, 2500),
    "model and monitor": (80000, 3500),
}
# key: (name, short name, role, effort, uses only data known at checkout, shown on the page's first chart)
_RULES = {
    "olist": ("Olist's dates", "Olist", "current", "none", True, True),
    "olist_plus_1": ("Olist's dates plus 1 day", "+1 day", "baseline", "one setting", True, True),
    "olist_plus_2": ("Olist's dates plus 2 days", "+2 days", "baseline", "one setting", True, True),
    "olist_plus_3": ("Olist's dates plus 3 days", "+3 days", "recommended", "one setting", True, True),
    "olist_plus_5": ("Olist's dates plus 5 days", "+5 days", "baseline", "one setting", True, True),
    "olist_by_state": ("Olist's dates plus days by state", "+ by state", "baseline", "small table", True, False),
    "extend_only": ("Model, only to extend a date", "Model extends", "model_candidate", "model", True, True),
    "safe": ("Checkout-safe model alone", "Model alone", "model_alone", "model", True, True),
    "v1": ("Version 1 model", "Version 1", "benchmark", "model", False, False),
    "constant": ("One number for everyone", "One number", "baseline", "one setting", True, False),
    "state": ("Quantile by customer state", "State table", "baseline", "small table", True, True),
    "route": ("Quantile by route", "Route table", "baseline", "small table", True, True),
    "guard_1": ("First guarded design", "First guard", "experimental", "model and monitor", True, False),
    "guard_2": ("Second guarded design", "Second guard", "experimental", "model and monitor", True, False),
}
RULES = {k: {"name": n, "short": s, "role": r, "effort": e, "build_cost": EFFORT[e][0], "running_cost": EFFORT[e][1], "checkout_safe": c, "main": m} for k, (n, s, r, e, c, m) in _RULES.items()}


def of_role(role: str) -> str:
    keys = [k for k, r in RULES.items() if r["role"] == role]
    assert len(keys) == 1, f"exactly one rule may be {role}"
    return keys[0]


CURRENT, RECOMMENDED, CANDIDATE, MODEL_ALONE, BENCHMARK = (of_role(r) for r in ("current", "recommended", "model_candidate", "model_alone", "benchmark"))
# Rules stored for every order and offered in the page's filters
STORED = [RECOMMENDED, CANDIDATE, MODEL_ALONE, BENCHMARK]

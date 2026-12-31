import json

import numpy as np
import pytest

from build import load
from business import DEFAULTS, grid, scenario, sensitivity
from db import ROOT
from decision import DEFAULTS as LIMITS
from decision import choose, evaluate, frontier
from experiments import bounds, non_inferior, obrien_fleming, per_arm
from operations import shrink
from registry import CURRENT, RECOMMENDED, RULES

X = {**DEFAULTS, "orders_per_month": 1000, "baseline_late": 0.08, "policy_late": 0.05, "support_cost": 10, "compensation_cost": 5, "other_cost": 5, "realization": 0.5, "implementation_cost": 1000, "running_cost_per_month": 50, "adoption": 0.5}


def test_by_hand():
    r = scenario(X)  # 6,000 orders x 3 points = 180 rescued, half of them save 20 each = 1,800
    assert (r["relabeled_orders"], r["orders_with_saving"], r["avoided_cost"]) == (pytest.approx(180), pytest.approx(90), pytest.approx(1800))
    assert (r["net_annual_benefit"], r["first_year_result"]) == (pytest.approx(1200), pytest.approx(200))
    assert (r["roi"], r["payback_months"]) == (pytest.approx(200 / 1600), pytest.approx(10))


@pytest.mark.parametrize("key,field", [("total_cost_override", "break_even_cost_per_late_order"), ("orders_per_month", "break_even_orders_per_month"), ("adoption", "break_even_adoption"), ("sales_change", "break_even_sales_change")])
def test_every_break_even_really_gives_zero(key, field):
    assert scenario({**X, key: scenario(X)[field]})["first_year_result"] == pytest.approx(0, abs=1e-6)


def test_total_replaces_the_parts():
    assert scenario({**X, "total_cost_override": 30})["cost_per_late_order"] == 30
    assert scenario({**X, "total_cost_override": 0})["cost_per_late_order"] == 0


def test_not_every_rescued_promise_saves_money():
    assert scenario({**X, "realization": 0})["avoided_cost"] == 0
    assert scenario({**X, "realization": 1})["avoided_cost"] == pytest.approx(2 * scenario(X)["avoided_cost"])
    assert 0 < DEFAULTS["realization"] < 1


def test_a_worse_rule_loses_money_and_cannot_break_even():
    r = scenario({**X, "policy_late": 0.09})
    assert r["avoided_cost"] < 0 and r["net_annual_benefit"] < 0
    assert r["payback_months"] is None and r["break_even_cost_per_late_order"] is None and r["break_even_orders_per_month"] is None and r["break_even_adoption"] is None


@pytest.mark.parametrize("change", [{"adoption": 0}, {"orders_per_month": 0}, {"implementation_cost": 0, "running_cost_per_month": 0}, {"margin_per_order": 0}, {"realization": 0}, {"baseline_late": 0, "policy_late": 0}])
def test_zero_inputs_do_not_break_it(change):
    for v in scenario({**X, **change}).values():
        assert v is None or np.isfinite(v)


def test_impossible_adoption_is_not_shown():
    assert scenario({**X, "implementation_cost": 1e9})["break_even_adoption"] is None


def test_lost_sales_can_turn_the_case():
    assert scenario({**X, "sales_change": -0.02})["first_year_result"] < 0 < scenario(X)["first_year_result"]
    assert DEFAULTS["sales_change"] == 0


def test_grid_equals_single_cases():
    g = grid(X, [0, 25], [0, -0.01])
    assert g[1][1] == scenario({**X, "total_cost_override": 25, "sales_change": -0.01})["first_year_result"]


def test_sensitivity_surrounds_the_base_case():
    base = scenario(X)["first_year_result"]
    assert all(s["low"] <= base <= s["high"] for s in sensitivity(X))


# ---- decisions

TABLE = load("policy")["tables"]["all"]


def test_standard_limits_lead_to_the_recommended_rule():
    assert choose(evaluate(TABLE, LIMITS), LIMITS["priority"]) == RECOMMENDED


def test_reasons_are_complete_and_true():
    for r in evaluate(TABLE, {**LIMITS, "max_extra": 2.5}):
        assert ("late" in r["why"]) == (r["late"] > LIMITS["max_late"])
        assert ("extra" in r["why"]) == (r["extra"] > 2.5)
        assert ("checkout" in r["why"]) == (not RULES[r["key"]]["checkout_safe"])
        assert r["eligible"] == (r["why"] == [])


def test_impossible_limits_give_no_rule():
    assert choose(evaluate(TABLE, {**LIMITS, "max_late": 0.0}), "cost") is None


def test_the_whole_range_is_a_harder_limit():
    easy, hard = ({r["key"] for r in evaluate(TABLE, {**LIMITS, "confidence": c}) if r["eligible"]} for c in ("point", "range"))
    assert hard < easy
    assert RECOMMENDED not in hard  # said openly in the documents


def test_today_is_kept_only_if_nothing_else_fits():
    x = {**LIMITS, "max_late": 1, "max_severe": 1, "max_extra": 0, "max_cost": 0}
    assert choose(evaluate(TABLE, x), "cost") == CURRENT


def test_frontier_by_brute_force():
    f = frontier(TABLE)
    for a in TABLE:
        beaten = any(b["promised_days"] <= a["promised_days"] and b["late"] <= a["late"] and b is not a and (b["promised_days"], b["late"]) != (a["promised_days"], a["late"]) for b in TABLE)
        assert (f[a["key"]] is not None) == beaten


# ---- experiments

def test_sample_size_against_a_known_value():
    assert per_arm(0.10, 0.05) == pytest.approx(435, abs=2)  # textbook value for 80% power, 5% two-sided
    assert non_inferior(0.5, 0.1) == pytest.approx(393, abs=2)


def test_repeated_looks_keep_false_alarms_at_five_percent():
    limits = obrien_fleming(3)
    assert limits == pytest.approx([3.471, 2.454, 2.004], abs=0.02)  # published O'Brien-Fleming values
    z = np.cumsum(np.random.default_rng(9).standard_normal((200_000, 3)), axis=1) / np.sqrt([1, 2, 3])
    assert (np.abs(z) > limits).any(axis=1).mean() == pytest.approx(0.05, abs=0.003)


def test_bounds_hold_the_truth_for_any_silent_group():
    rng = np.random.default_rng(4)
    for _ in range(200):
        a, b, ra, rb, ua, ub = rng.random(6)
        x = bounds(a, b, ra, rb)
        truth = (b * rb + ub * (1 - rb)) - (a * ra + ua * (1 - ra))
        assert x["lowest"] - 1e-9 <= truth <= x["highest"] + 1e-9


def test_plan_counts_customers_and_looks():
    p = json.loads((ROOT / "results/experiments.json").read_text())["promise"]
    assert p["clustering"]["design_effect"] >= 1 and p["looks"]["size_factor"] > 1
    assert p["options"][1]["orders_per_arm"] > per_arm(p["baseline_late"], p["baseline_late"] - 0.015)
    assert p["options"][1]["customers_per_arm"] < p["options"][1]["orders_per_arm"]


def test_planned_power_is_reached_in_simulation():
    s = json.loads((ROOT / "results/experiments.json").read_text())["survey"]["simulated"]
    assert 0.77 < s["power"] < 0.83 and 0.035 < s["false_alarms"] < 0.065


def test_shrinkage_recovers_a_known_prior():
    rng = np.random.default_rng(1)
    n = rng.integers(5, 200, 3000)
    a, b = shrink(rng.binomial(n, rng.beta(2, 18, 3000)), n)
    assert a / (a + b) == pytest.approx(0.1, abs=0.01)

import json

import numpy as np
import pytest

from business import DEFAULTS, scenario, sensitivity
from db import ROOT
from experiments import non_inferior, per_arm
from operations import shrink

X = {**DEFAULTS, "orders_per_month": 1000, "baseline_late": 0.08, "policy_late": 0.05, "support_cost": 10, "compensation_cost": 5, "other_cost": 5, "implementation_cost": 1000, "running_cost_per_month": 100, "adoption": 0.5}


def test_by_hand():
    r = scenario(X)  # 6,000 orders a year x 3 points = 180 late orders x 20 = 3,600
    assert r["late_orders_avoided"] == pytest.approx(180)
    assert r["avoided_cost"] == pytest.approx(3600)
    assert r["net_annual_benefit"] == pytest.approx(2400)
    assert r["first_year_result"] == pytest.approx(1400)
    assert r["roi"] == pytest.approx(1400 / 2200)
    assert r["payback_months"] == pytest.approx(5)
    assert r["break_even_cost_per_late_order"] == pytest.approx(2200 / 180)


def test_break_even_gives_zero():
    assert scenario({**X, "total_cost_override": scenario(X)["break_even_cost_per_late_order"]})["first_year_result"] == pytest.approx(0)


def test_total_replaces_the_parts():
    assert scenario({**X, "total_cost_override": 30})["cost_per_late_order"] == 30
    assert scenario({**X, "total_cost_override": 0})["cost_per_late_order"] == 0


def test_a_worse_rule_loses_money_and_never_pays_back():
    r = scenario({**X, "policy_late": 0.09})
    assert r["avoided_cost"] < 0 and r["net_annual_benefit"] < 0
    assert r["payback_months"] is None and r["break_even_cost_per_late_order"] is None


def test_nothing_spent_has_no_return():
    assert scenario({**X, "implementation_cost": 0, "running_cost_per_month": 0})["roi"] is None


def test_sales_gain_is_zero_unless_entered():
    assert DEFAULTS["conversion_gain_per_month"] == 0


def test_sensitivity_surrounds_the_base_case():
    base = scenario(X)["first_year_result"]
    assert all(s["low"] <= base <= s["high"] for s in sensitivity(X))


def test_sample_size_against_a_known_value():
    assert per_arm(0.10, 0.05) == pytest.approx(435, abs=2)  # textbook value for 80% power, 5% two-sided
    assert non_inferior(0.5, 0.1) == pytest.approx(393, abs=2)


def test_planned_power_is_reached_in_simulation():
    s = json.loads((ROOT / "results/experiments.json").read_text())["survey"]["simulated"]
    assert 0.77 < s["power"] < 0.83
    assert 0.035 < s["false_alarms"] < 0.065


def test_shrinkage_recovers_a_known_prior():
    rng = np.random.default_rng(1)
    n = rng.integers(5, 200, 3000)
    a, b = shrink(rng.binomial(n, rng.beta(2, 18, 3000)), n)
    assert a / (a + b) == pytest.approx(0.1, abs=0.01)

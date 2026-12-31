"""python src/experiments.py  ->  results/experiments.json: sample sizes for two PROPOSED experiments. None has been run."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from db import connect, frame, write_json

ALPHA, POWER = 0.05, 0.8


def per_arm(p0: float, p1: float) -> int:
    """Two-sided test of two shares, equal groups."""
    z = stats.norm.ppf(1 - ALPHA / 2) * np.sqrt(2 * (p0 + p1) / 2 * (1 - (p0 + p1) / 2)) + stats.norm.ppf(POWER) * np.sqrt(p0 * (1 - p0) + p1 * (1 - p1))
    return int(np.ceil((z / (p0 - p1)) ** 2))


def non_inferior(p: float, margin: float) -> int:
    """One-sided 2.5%: the new share is not lower than the old one by more than `margin`, if they are truly equal."""
    return int(np.ceil((stats.norm.ppf(1 - ALPHA / 2) + stats.norm.ppf(POWER)) ** 2 * 2 * p * (1 - p) / margin**2))


def rejects(a: np.ndarray, b: np.ndarray) -> bool:
    p = (a.sum() + b.sum()) / (len(a) + len(b))
    se = np.sqrt(p * (1 - p) * (1 / len(a) + 1 / len(b)))
    return bool(se > 0 and abs(a.mean() - b.mean()) / se > stats.norm.ppf(1 - ALPHA / 2))


def main() -> None:
    rng = np.random.default_rng(11)
    with connect() as c:
        d = frame(c, "SELECT d.*, p.policy_days FROM mart.delivery d LEFT JOIN mart.policy_order p USING (order_id)")
    late = d[d.is_late.astype(bool) & d.score.notna()]
    waiting = late[pd.to_datetime(late.survey_sent_on) <= late.delivered_at.dt.normalize()]
    recent = waiting[waiting.purchased_at >= "2018-04-01"]
    p0 = float((waiting.score <= 2).mean())
    survey = {"baseline_low_score": p0, "eligible_per_month": {"whole_period": len(waiting) / 19, "april_to_july_2018": len(recent) / 4}, "options": []}
    for drop in (0.05, 0.08, 0.10, 0.15):
        n = per_arm(p0, p0 - drop)
        survey["options"].append({"smallest_effect": drop, "per_arm": n, "months_at_average_volume": 2 * n / survey["eligible_per_month"]["whole_period"], "months_at_recent_volume": 2 * n / survey["eligible_per_month"]["april_to_july_2018"]})
    pick = survey["options"][2]
    sims = [rejects(rng.random(pick["per_arm"]) < p0, rng.random(pick["per_arm"]) < p0 - pick["smallest_effect"]) for _ in range(4000)]
    null = [rejects(rng.random(pick["per_arm"]) < p0, rng.random(pick["per_arm"]) < p0) for _ in range(4000)]
    survey["simulated"] = {"effect": pick["smallest_effect"], "per_arm": pick["per_arm"], "power": float(np.mean(sims)), "false_alarms": float(np.mean(null))}

    t = d[d.policy_days.notna()]
    old, new = (t.actual_days > t.promised_days).to_numpy(), (t.actual_days > t.policy_days).to_numpy()
    per_week = len(t) / (t.purchased_at.max() - t.purchased_at.min()).days * 7
    promise = {"baseline_late": old.mean(), "orders_per_week": per_week, "options": []}
    for drop in (0.01, 0.015, 0.02, 0.03):
        n = per_arm(old.mean(), old.mean() - drop)
        promise["options"].append({"smallest_effect": drop, "per_arm": n, "weeks": 2 * n / per_week})
    n = promise["options"][1]["per_arm"]
    runs = []
    for _ in range(2000):  # historical orders are dealt to two groups; each gets the date its group would have shown
        i = rng.permutation(len(t))[: 2 * n]
        runs.append(rejects(old[i[:n]], new[i[n:]]))
    promise["replayed"] = {"per_arm": n, "power": float(np.mean(runs)), "difference_in_history": float(new.mean() - old.mean()), "note": "Replays history. It checks the size of the test, not whether customers accept longer dates."}
    # Longer dates may put buyers off. The data has no visits, so the baseline conversion is an assumption.
    promise["conversion_guardrail"] = [{"assumed_conversion": p, "margin": round(0.05 * p, 5), "visitors_per_arm": non_inferior(p, 0.05 * p)} for p in (0.01, 0.02, 0.03)]
    write_json("experiments", {"alpha": ALPHA, "power": POWER, "survey": survey, "promise": promise})
    print(survey, promise, sep="\n")


if __name__ == "__main__":
    main()

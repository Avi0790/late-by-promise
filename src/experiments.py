"""python src/experiments.py  ->  results/experiments.json: sample sizes for two PROPOSED experiments. None has been run."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from db import connect, frame, write_json
from registry import RECOMMENDED

ALPHA, POWER = 0.05, 0.8
LOOKS = 3  # planned looks at the late rate, equally spaced


def per_arm(p0: float, p1: float, alpha: float = ALPHA) -> int:
    """Two-sided test of two shares, equal groups."""
    m = (p0 + p1) / 2
    z = stats.norm.ppf(1 - alpha / 2) * np.sqrt(2 * m * (1 - m)) + stats.norm.ppf(POWER) * np.sqrt(p0 * (1 - p0) + p1 * (1 - p1))
    return int(np.ceil((z / (p0 - p1)) ** 2))


def non_inferior(p: float, margin: float) -> int:
    """One-sided 2.5%: the new share is not lower than the old one by more than `margin`, if they are truly equal."""
    return int(np.ceil((stats.norm.ppf(1 - ALPHA / 2) + stats.norm.ppf(POWER)) ** 2 * 2 * p * (1 - p) / margin**2))


def obrien_fleming(looks: int, n: int = 400_000, seed: int = 2) -> list[float]:
    """Limits for |z| at each planned look that keep false alarms at 5% overall. Found by simulation, strict early, normal at the end."""
    rng = np.random.default_rng(seed)
    z = np.cumsum(rng.standard_normal((n, looks)), axis=1) / np.sqrt(np.arange(1, looks + 1))
    peak = np.max(np.abs(z) * np.sqrt(np.arange(1, looks + 1) / looks), axis=1)
    c = np.quantile(peak, 1 - ALPHA)
    return [float(c / np.sqrt(k / looks)) for k in range(1, looks + 1)]


def clustering(d: pd.DataFrame) -> dict:
    """How alike are orders of one customer? Design effect = 1 + (average cluster size, weighted - 1) x correlation."""
    g = d.groupby("person_id").is_late.agg(["size", "sum", "mean"])
    n, k, p = g["size"].sum(), len(g), d.is_late.mean()
    between = (g["size"] * (g["mean"] - p) ** 2).sum() / (k - 1)
    within = (g["sum"] * (1 - g["mean"])).sum() / (n - k)
    m0 = (n - (g["size"] ** 2).sum() / n) / (k - 1)
    icc = (between - within) / (between + (m0 - 1) * within)
    size = (g["size"] ** 2).sum() / n
    return {"orders_per_customer": n / k, "correlation": icc, "design_effect": 1 + (size - 1) * max(0.0, icc)}


def rejects(a: np.ndarray, b: np.ndarray) -> bool:
    p = (a.sum() + b.sum()) / (len(a) + len(b))
    se = np.sqrt(p * (1 - p) * (1 / len(a) + 1 / len(b)))
    return bool(se > 0 and abs(a.mean() - b.mean()) / se > stats.norm.ppf(1 - ALPHA / 2))


def bounds(p_control: float, p_treated: float, r_control: float, r_treated: float) -> dict:
    """The difference in low ratings among ALL assigned orders, if everyone who did not answer was unhappy in one group and
    happy in the other. The truth has to lie between the two."""
    a, b = p_control * r_control, p_treated * r_treated
    return {"answer_control": r_control, "answer_treated": r_treated, "among_those_who_answer": p_treated - p_control, "lowest": b - (a + 1 - r_control), "highest": b + 1 - r_treated - a}


def main() -> None:
    rng = np.random.default_rng(11)
    with connect() as c:
        d = frame(c, f"SELECT d.*, p.{RECOMMENDED} AS new_days FROM mart.delivery d LEFT JOIN mart.policy_order p USING (order_id)")
    d["is_late"] = d.is_late.astype(bool)
    late = d[d.is_late & d.score.notna()]
    waiting = late[pd.to_datetime(late.survey_sent_on) <= late.delivered_at.dt.normalize()]
    recent = waiting[waiting.purchased_at >= "2018-04-01"]
    p0, effect = float((waiting.score <= 2).mean()), 0.10
    volume = {"whole_period": len(waiting) / 19, "april_to_july_2018": len(recent) / 4}
    options = []
    for drop in (0.05, 0.08, effect, 0.15):
        n = per_arm(p0, p0 - drop)
        options.append({"smallest_effect": drop, "answers_per_arm": n, **{f"assigned_if_{int(100 * r)}_percent_answer": int(np.ceil(n / r)) for r in (0.4, 0.6, 0.8)}, "months_at_average_volume": 2 * n / 0.6 / volume["whole_period"], "months_at_recent_volume": 2 * n / 0.6 / volume["april_to_july_2018"]})
    n = options[2]["answers_per_arm"]
    sims = [rejects(rng.random(n) < p0, rng.random(n) < p0 - effect) for _ in range(4000)]
    null = [rejects(rng.random(n) < p0, rng.random(n) < p0) for _ in range(4000)]
    survey = {"baseline_low_score": p0, "eligible_per_month": volume, "options": options, "simulated": {"effect": effect, "per_arm": n, "power": float(np.mean(sims)), "false_alarms": float(np.mean(null))},
              "missing_answers": [bounds(p0, p0 - effect, *r) for r in ((0.95, 0.95), (0.8, 0.8), (0.6, 0.6), (0.6, 0.5))]}

    t = d[d.new_days.notna()]
    old, new = (t.actual_days > t.promised_days).to_numpy(), (t.actual_days > t.new_days).to_numpy()
    limits, cl = obrien_fleming(LOOKS), clustering(t)
    more_looks = (limits[-1] / stats.norm.ppf(1 - ALPHA / 2)) ** 2
    per_week = len(t) / (t.purchased_at.max() - t.purchased_at.min()).days * 7
    promise = {"rule": RECOMMENDED, "baseline_late": old.mean(), "expected_late": new.mean(), "orders_per_week": per_week, "clustering": cl, "looks": {"number": LOOKS, "limits": limits, "size_factor": more_looks}, "options": []}
    for drop in (0.01, 0.015, 0.02, 0.03):
        n = int(np.ceil(per_arm(old.mean(), old.mean() - drop) * cl["design_effect"] * more_looks))
        promise["options"].append({"smallest_effect": drop, "orders_per_arm": n, "customers_per_arm": int(np.ceil(n / cl["orders_per_customer"])), "weeks": 2 * n / per_week})
    n = promise["options"][1]["orders_per_arm"]
    runs = []
    for _ in range(2000):  # historical orders are dealt to two groups; each gets the date its group would have shown
        i = rng.permutation(len(t))[: 2 * n]
        runs.append(rejects(old[i[:n]], new[i[n:]]))
    promise["replayed"] = {"per_arm": n, "power": float(np.mean(runs)), "difference_in_history": float(new.mean() - old.mean())}
    # Visits are not in the data, so conversion rates are assumptions. The limit is one-sided: only a fall matters.
    promise["conversion_guardrail"] = [{"assumed_conversion": p, "relative_margin": r, "margin": r * p, "visitors_per_arm": non_inferior(p, r * p)} for p in (0.01, 0.02, 0.03) for r in (0.05, 0.10)]
    write_json("experiments", {"alpha": ALPHA, "power": POWER, "survey": survey, "promise": promise})
    print(survey, promise, sep="\n")


if __name__ == "__main__":
    main()

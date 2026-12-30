"""python src/build.py  ->  README.md and site/index.html. Every number in them comes from results/*.json."""

import base64
import json
import re

from db import ROOT


def facts() -> tuple[dict, dict, dict]:
    f, p = (json.loads((ROOT / f"results/{n}.json").read_text()) for n in ("findings", "promise"))
    pct = lambda v, d=1: f"{100 * v:.{d}f}%"
    s, r, sl, lq = f["survey_timing"], f["repeat"], f["sellers"], f["late_and_score"]
    who = {x["situation"]: x for x in f["sql"]["02_who_was_late"]["rows"]}
    pay = {x["result"]: x for x in f["sql"]["08_payment_match"]["rows"]}
    one = p["checks"]["without_one_month"].values()
    m = {x["month"]: x for x in p["by_month"]}
    t = {
        "orders": f"{f['orders']:,}", "late": pct(f["late_rate"]), "one_in": str(round(1 / f["late_rate"])), "promised": f"{f['avg_promised']:.1f}", "actual": f"{f['avg_actual']:.1f}", "promised0": f"{f['avg_promised']:.0f}", "actual0": f"{f['avg_actual']:.0f}",
        "seller_share": pct(who["Seller missed the handover limit"]["share_of_late_orders"], 0), "carrier_share": pct(who["Seller on time, late afterwards"]["share_of_late_orders"], 0),
        "gap": f"{abs(s['gap']):.1f}", "gap_lo": f"{abs(s['ci'][1]):.1f}", "gap_hi": f"{abs(s['ci'][0]):.1f}", "gap_n": f"{s['n']:,}", "sent_share": pct(s["sent_by_arrival_share"], 0), "sent_days": f"{s['median_days_after_promise']:.0f}",
        "low_late": pct(lq["low_score_late"], 0), "low_ok": pct(lq["low_score_on_time"], 0), "low_from_late": pct(lq["share_of_low_scores_from_late"], 0),
        "rep_late": pct(r["late"], 2), "rep_ok": pct(r["on_time"], 2), "rep_or": f"{r['odds_ratio']:.2f}", "rep_lo": f"{r['or_ci'][0]:.2f}", "rep_hi": f"{r['or_ci'][1]:.2f}", "rep_p": f"{r['p_value']:.2f}", "rep_n": f"{r['n_late']:,}",
        "flagged": str(sl["flagged"]), "sellers": f"{sl['sellers']:,}", "fl_orders": pct(sl["flagged_orders_share"], 0), "fl_missed": pct(sl["flagged_missed_share"], 0), "naive": str(sl["naive_flagged"]), "naive_small": str(sl["naive_under_5_orders"]), "miss_mean": pct(sl["mean_rate"]),
        "test_n": f"{p['test_orders']:,}", "o_days": f"{p['olist']['days']:.1f}", "o_late": pct(p["olist"]["late"]), "m_days": f"{p['days_at_olist_late_rate']['model']:.1f}", "t_days": f"{p['days_at_olist_late_rate']['state']:.1f}", "saved": f"{p['days_saved']:.1f}", "s_lo": f"{p['days_saved_ci'][0]:.1f}", "s_hi": f"{p['days_saved_ci'][1]:.1f}",
        "one_lo": f"{min(one):.1f}", "one_hi": f"{max(one):.1f}", "nohand": f"{p['checks']['without_handover_date']:.1f}", "march_m": pct(m["2018-03"]["model_late"]), "march_o": pct(m["2018-03"]["olist_late"]), "june_o": f"{m['2018-06']['olist_days']:.1f}", "june_m": f"{m['2018-06']['model_days']:.1f}",
        "g0_days": f"{p['checks']['without_gap']['days']:.1f}", "g0_late": pct(p["checks"]["without_gap"]["late"]), "g0_saved": f"{p['checks']['without_gap']['saved']:.1f}",
        "q9_days": f"{next(c['days'] for c in p['curves']['model'] if c['q'] == 0.9):.1f}", "q9_late": pct(next(c["late"] for c in p["curves"]["model"] if c["q"] == 0.9)),
        "month_table": "\n".join(f"| {x['month']} | {x['orders']:,} | {x['olist_days']:.1f} | {pct(x['olist_late'])} | {x['model_days']:.1f} | {pct(x['model_late'])} |" for x in p["by_month"]),
        "pay_ok": pct(pay["Equal"]["share"], 2), "pay_off": str(sum(v["orders"] for k, v in pay.items() if k != "Equal")),
    }
    return t, f, p


def fill(text: str, t: dict) -> str:
    for k, v in t.items():
        text = text.replace(f"[[{k}]]", v)
    if left := re.findall(r"\[\[\w+\]\]", text):
        raise SystemExit(f"no value for {left}")
    return text


if __name__ == "__main__":
    t, f, p = facts()
    data = {"hist": f["sql"]["10_arrival_vs_promise"]["rows"], "curves": p["curves"], "olist": p["olist"], "months": p["by_month"], "score": f["sql"]["03_score_by_days_late"]["rows"], "survey": f["survey_timing"]["by_day"], "sellers": f["sellers"]["top"], "states": p["by_state"]}
    (ROOT / "README.md").write_text(fill((ROOT / "templates/README.md").read_text(), t))
    t["font"] = base64.b64encode((ROOT / "templates/archivo.woff2").read_bytes()).decode()
    page = fill((ROOT / "templates/index.html").read_text(), t)
    (ROOT / "site").mkdir(exist_ok=True)
    (ROOT / "site/index.html").write_text(page.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")).replace("</", "<\\/")))

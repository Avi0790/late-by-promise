"""python src/build.py  ->  README.md, docs/*.md and site/index.html. Every number in them comes from results/*.json."""

import base64
import json
import re
from datetime import date

from business import DEFAULTS, SCENARIOS, scenario
from db import ROOT

DOCS = ["executive-memo", "business-requirements", "analytical-audit", "methodology", "experiment-plan", "data-quality"]


def load(name: str) -> dict:
    return json.loads((ROOT / f"results/{name}.json").read_text())


def pct(v, d=1):
    return f"{100 * v:.{d}f}%"


def pp(v, d=1):
    return f"{abs(100 * v):.{d}f}"


def day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%B %Y}"


def rows(lines) -> str:
    return "\n".join("| " + " | ".join(str(c) for c in line) + " |" for line in lines)


def facts() -> dict:
    f, p, o, c, y, q, e = (load(n) for n in ("findings", "promise", "operations", "customers", "policy", "quality", "experiments"))
    who = {x["situation"]: x for x in f["sql"]["02_who_was_late"]["rows"]}
    pay = {x["result"]: x for x in f["sql"]["08_payment_match"]["rows"]}
    rule = {x["key"]: x for x in y["table"]}
    s, r, rv, sl, sd, rg = c["survey_timing"], c["repeat"], c["reviews"], o["sellers"], o["slowdown"], o["regions"]
    one = p["checks"]["without_one_month"].values()
    v1, pol, ol, st = rule["v1_model"], rule["policy"], rule["olist"], rule["state"]
    fc, due = sl["forward_check"], sd["by_promised_date"]
    state = {x["state"]: x for x in y["states"]}
    route = {x["name"]: x for x in rg["route_type"]}
    pv = y["policy_vs"]["without_guard"]
    set2 = y["settings"]["second"]
    base = scenario({**DEFAULTS, "baseline_late": ol["late"], "policy_late": v1["late"]})
    # Two sentences in the documents depend on a result. The build stops if the result stops supporting them.
    assert all(y["v1_vs"][k]["pinball"]["ci"][1] < 0 for k in ("constant", "state", "route")), "the model no longer beats the simple rules"
    assert base["first_year_result"] < 0, "the example now pays for itself: change the memo"
    return {
        "orders": f"{f['orders']:,}", "late": pct(f["late_rate"]), "late_upper": pct(f["late_rate_upper"]), "never": f"{f['never_recorded']:,}", "one_in": str(round(1 / f["late_rate"])), "promised": f"{f['avg_promised']:.1f}", "actual": f"{f['avg_actual']:.1f}", "promised0": f"{f['avg_promised']:.0f}", "actual0": f"{f['avg_actual']:.0f}", "slack": f"{f['avg_promised'] - f['avg_actual']:.0f}",
        "aug_n": f"{int(f['august']['orders']):,}", "aug_late": pct(f["august"]["late_rate"]),
        "seller_share": pct(who["late handover"]["share_of_late_orders"], 0), "after_share": pct(who["late after timely handover"]["share_of_late_orders"], 0), "covers": pct(who["late handover"]["share_where_handover_overrun_covers_the_delay"], 0), "unattr": str(who["cannot be attributed"]["late_orders"]),
        # rules fixed in advance
        "test_n": f"{ol['orders']:,}", "target": pct(y["settings"]["target_late_rate"], 0), "o_days": f"{ol['promised_days']:.1f}", "o_late": pct(ol["late"]), "v_days": f"{v1['promised_days']:.1f}", "v_late": pct(v1["late"]), "v_more": f"{v1['vs_olist']['days']['difference']:.1f}", "v_more_ci": "{:.1f} to {:.1f}".format(*v1["vs_olist"]["days"]["ci"]), "v_fewer": pp(v1["vs_olist"]["late"]["difference"]), "v_fewer_ci": f"{pp(v1['vs_olist']['late']['ci'][1])} to {pp(v1['vs_olist']['late']['ci'][0])}", "v_cut": pct(1 - v1["late"] / ol["late"], 0),
        "p_days": f"{pol['promised_days']:.1f}", "p_late": pct(pol["late"]), "p_more": f"{pol['vs_olist']['days']['difference']:.1f}", "first_days": f"{rule['first_design']['promised_days']:.1f}", "first_late": pct(rule["first_design"]["late"]), "s_days": f"{st['promised_days']:.1f}", "s_late": pct(st["late"]),
        "v_pin": f"{v1['pinball']:.2f}", "o_pin": f"{ol['pinball']:.2f}", "p_pin": f"{pol['pinball']:.2f}", "s_pin": f"{st['pinball']:.2f}", "safe_days": f"{rule['safe_uncorrected']['promised_days']:.1f}", "safe_late": pct(rule["safe_uncorrected"]["late"]), "safe_pin": f"{rule['safe_uncorrected']['pinball']:.2f}",
        "extra": str(set2["extra_days"]), "guard_pin": f"{pv['pinball']['difference']:+.2f}", "guard_pin_ci": "{:+.2f} to {:+.2f}".format(*pv["pinball"]["ci"]), "mar_o": pct(y["march"]["olist"]["late"]), "mar_w": pct(y["march"]["without_guard"]["late"]), "mar_p": pct(y["march"]["policy"]["late"]), "oth_w": pct(y["other_months"]["without_guard"]["late"]), "oth_p": pct(y["other_months"]["policy"]["late"]), "oth_w_pin": f"{y['other_months']['without_guard']['pinball']:.2f}", "oth_p_pin": f"{y['other_months']['policy']['pinball']:.2f}", "mar_w_pin": f"{y['march']['without_guard']['pinball']:.2f}", "mar_p_pin": f"{y['march']['policy']['pinball']:.2f}",
        "alarm_from": day(min(m["monday"] for m in y["monitor"] if m["alarm"] and m["monday"] >= "2017-11-01")), "alarm_to": day(max(m["monday"] for m in y["monitor"] if m["alarm"])), "band_got": pct(y["interval_10_90"]["got"]), "limit_link": f"{o['limit_and_promise']['days_per_day']:.1f}", "limit_n": f"{o['limit_and_promise']['orders']:,}", "limit_r2": f"{o['limit_and_promise']['r2_without']:.2f} to {o['limit_and_promise']['r2_with']:.2f}", "cross": pct(p["checks"]["orders_with_quantile_crossing_before_repair"]), "cross_max": f"{p['checks']['largest_crossing_days']:.0f}",
        "rule_table": rows([x["name"], f"{x['promised_days']:.1f}", pct(x["late"]), f"{100 * x['late_ci'][0]:.1f} to {100 * x['late_ci'][1]:.1f}%", f"{x['pinball']:.2f}", pct(x["severe"]), f"{x['days_late_when_late']:.1f}", f"{pct(x['worst_month_late'])} ({x['worst_month']})"] for x in y["table"]),
        "dev_table": rows([{"olist": "Olist's dates", "constant": "One number for everyone", "state": "Quantile by customer state", "route": "Quantile by route", "v1_model": "Version 1 model"}[x["rule"]], f"{x['promised_days']:.1f}", pct(x["late"]), f"{x['pinball']:.2f}"] for x in y["tried"]["reference"]),
        "state_table": rows([x["state"], f"{x['orders']:,}", pct(x["olist"]["late"]), pct(x["v1_model"]["late"]), pct(x["policy"]["late"]), f"{x['olist']['promised_days']:.1f}", f"{x['v1_model']['promised_days']:.1f}"] for x in sorted(y["states"], key=lambda v: -v["orders"])),
        "mg_o": pct(state["MG"]["olist"]["late"]), "mg_v": pct(state["MG"]["v1_model"]["late"]), "states_worse": str(sum(x["v1_model"]["late"] > x["olist"]["late"] for x in y["states"])), "states_n": str(len(y["states"])),
        # hindsight
        "saved": f"{p['days_saved']:.1f}", "h_lo": f"{p['days_saved_ci'][0]:.1f}", "h_hi": f"{p['days_saved_ci'][1]:.1f}", "h_days": f"{p['days_at_olist_late_rate']['model']:.1f}", "h_state": f"{p['days_at_olist_late_rate']['state']:.1f}", "one_lo": f"{min(one):.1f}", "one_hi": f"{max(one):.1f}", "nobuffer": f"{p['checks']['without_olists_strike_buffer']:.1f}", "nohand": f"{p['checks']['without_handover_date']:.1f}", "nogap": f"{p['checks']['without_gap']['saved']:.1f}",
        # slowdown
        "sl_before": pct(sd["before"]["late"]), "sl_slow": pct(sd["slow"]["late"]), "tr_before": f"{sd['before']['transit']:.1f}", "tr_slow": f"{sd['slow']['transit']:.1f}", "ha_before": f"{sd['before']['handling']:.1f}", "ha_slow": f"{sd['slow']['handling']:.1f}", "pr_before": f"{sd['before']['promised']:.1f}", "pr_slow": f"{sd['slow']['promised']:.1f}", "if_moved": pct(sd["late_if_parcels_moved_as_before"]), "if_promised": pct(sd["late_if_promises_as_long_as_before"]), "wk_before": f"{sd['before']['weekly_orders']:,.0f}", "wk_slow": f"{sd['slow']['weekly_orders']:,.0f}",
        "due_before": pct(due["five_weeks_before_strike"]["late"]), "due_after": pct(due["four_weeks_from_strike"]["late"]), "due_jan": pct(due["january"]["late"]), "rj_before": pct(next(g for g in sd["groups"] if g["name"] == "RJ" and g["kind"] == "Customer state")["late_before"]), "rj_slow": pct(next(g for g in sd["groups"] if g["name"] == "RJ" and g["kind"] == "Customer state")["late_slow"]),
        # regions
        "same": pct(route["Same state"]["late"]), "inter": pct(route["Between states"]["late"]), "top10_late": pct(rg["top10_routes_share_of_late"], 0), "top10_orders": pct(rg["top10_routes_share_of_orders"], 0), "near": pct(rg["distance"][0]["late"]), "far": pct(rg["distance"][-1]["late"]),
        # sellers
        "flagged": str(sl["flagged"]), "sellers": f"{sl['sellers']:,}", "fl_orders": pct(sl["flagged_orders_share"], 0), "fl_missed": pct(sl["flagged_missed_share"], 0), "naive": str(sl["naive_flagged"]), "naive_small": str(sl["naive_under_5_orders"]), "miss_mean": pct(sl["mean_rate"]), "fw_n": str(fc["still_selling"]["sellers"]), "fw_past": pct(fc["still_selling"]["past_rate"], 0), "fw_later": pct(fc["still_selling"]["later_rate"], 0), "fw_other": pct(fc["others"]["later_rate"], 0), "fw_raw": pct(fc["raw_rate_only"]["later_rate"], 0), "fw_above": pct(fc["stayed_above_average"], 0), "rank_cor": f"{sl['stability']['rank_correlation']:.2f}", 
        "st_both": str(sl["stability"]["flagged_both"]), "st_first": str(sl["stability"]["flagged_first"]), "st_n": str(sl["stability"]["sellers_compared"]), "multi": f"{sl['all_orders_check']['multi_orders']:,}", "multi_late": pct(sl["all_orders_check"]["late_rate_multi"]),
        # customers
        "gap": f"{abs(s['gap']):.1f}", "gap_lo": f"{abs(s['ci'][1]):.1f}", "gap_hi": f"{abs(s['ci'][0]):.1f}", "gap_n": f"{s['n']:,}", "gap_same": f"{abs(s['if_same_day_counts_as_after']['gap']):.1f}", "gap_none": f"{abs(s['without_same_day']['gap']):.1f}", "gap_low": pp(s["low_score_gap"]["gap"], 0), "sent_share": pct(s["sent_by_arrival_share"], 0), "sent_days": f"{s['median_days_after_promise']:.0f}", "low_late": pct(rv["low_late"], 0), "low_ok": pct(rv["low_on_time"], 0), 
        "adj_late": pct(rv["adjusted_low_late"], 0), "adj_ok": pct(rv["adjusted_low_on_time"], 0), "low_from_late": pct(rv["share_of_low_from_late"], 0), 
        "rev_late": pct(rv["coverage"]["with_review_late"]), "rev_ok": pct(rv["coverage"]["with_review_on_time"]),
        "rep_late": pct(r["late"], 2), "rep_ok": pct(r["on_time"], 2), "rep_or": f"{r['odds_ratio']:.2f}", "rep_lo": f"{r['or_ci'][0]:.2f}", "rep_hi": f"{r['or_ci'][1]:.2f}", "rep_p": f"{r['p_value']:.2f}", "rep_n": f"{r['n_late']:,}", "hr": f"{r['survival']['hazard_ratio']:.2f}", "hr_lo": f"{r['survival']['ci'][0]:.2f}", "hr_hi": f"{r['survival']['ci'][1]:.2f}", "hr_p": f"{r['survival']['p_value']:.2f}", "sens_lo": f"{min(v['odds_ratio'] for v in r['sensitivity'].values()):.2f}", "sens_hi": f"{max(v['odds_ratio'] for v in r['sensitivity'].values()):.2f}",
        "repeat_table": rows([k.replace("_", " "), v["days"], f"{v['n_late']:,}", pct(v["late"], 2), pct(v["on_time"], 2), f"{v['odds_ratio']:.2f} ({v['or_ci'][0]:.2f} to {v['or_ci'][1]:.2f})"] for k, v in {"main definition": r, **r["sensitivity"]}.items()),
        # quality, experiments, business
        "quality_table": rows([x["problem"], f"{x['rows']:,}", pct(x["share"], 2), x["severity"], x["handling"], "" if x["largest_change"] is None else f"{100 * x['largest_change']:.2f} points"] for x in q["checks"]),
        "pay_ok": pct(pay["Equal"]["share"], 2), "pay_off": str(sum(v["orders"] for k, v in pay.items() if k != "Equal")),
        "xa_base": pct(e["survey"]["baseline_low_score"], 0), "xa_n": f"{e['survey']['options'][2]['per_arm']:,}", "xa_effect": pp(e["survey"]["options"][2]["smallest_effect"], 0), "xa_months": f"{e['survey']['options'][2]['months_at_recent_volume']:.1f}", "xa_power": pct(e["survey"]["simulated"]["power"], 0), "xa_false": pct(e["survey"]["simulated"]["false_alarms"]), "xa_month_n": f"{e['survey']['eligible_per_month']['april_to_july_2018']:.0f}",
        "xa_table": rows([f"{100 * v['smallest_effect']:.0f} points", f"{v['per_arm']:,}", f"{v['months_at_average_volume']:.1f}", f"{v['months_at_recent_volume']:.1f}"] for v in e["survey"]["options"]),
        "xb_table": rows([f"{100 * v['smallest_effect']:.1f} points", f"{v['per_arm']:,}", f"{v['weeks']:.1f}"] for v in e["promise"]["options"]), "xb_conv": rows([pct(v["assumed_conversion"], 0), pct(v["margin"], 2), f"{v['visitors_per_arm']:,}"] for v in e["promise"]["conversion_guardrail"]), "xb_n": f"{e['promise']['options'][1]['per_arm']:,}", "xb_weeks": f"{e['promise']['options'][1]['weeks']:.1f}", "xb_week_n": f"{e['promise']['orders_per_week']:,.0f}",
        "bz_avoid": f"{base['late_orders_avoided']:,.0f}", "bz_even": f"{base['break_even_cost_per_late_order']:.0f}", "bz_cost": f"{base['cost_per_late_order']:.0f}", "bz_orders": f"{DEFAULTS['orders_per_month']:,}", "bz_adopt": pct(DEFAULTS["adoption"], 0),
    }


def fill(text: str, t: dict) -> str:
    for k, v in t.items():
        text = text.replace(f"[[{k}]]", v)
    if left := re.findall(r"\[\[\w+\]\]", text):
        raise SystemExit(f"no value for {left}")
    return text


def page_data() -> dict:
    f, p, o, c, y, q = (load(n) for n in ("findings", "promise", "operations", "customers", "policy", "quality"))
    rule = {x["key"]: x for x in y["table"]}
    return {
        "hist": f["sql"]["10_arrival_vs_promise"]["rows"], "curves": p["curves"], "olist": p["olist"], "rules": [{k: v for k, v in x.items() if k not in ("vs_olist",)} for x in y["table"]], "stateRules": y["states"], "monitor": y["monitor"],
        "slow": {k: o["slowdown"][k] for k in ("before", "slow", "groups", "weekly_by_promised_date")} | {"ifMoved": o["slowdown"]["late_if_parcels_moved_as_before"], "ifPromised": o["slowdown"]["late_if_promises_as_long_as_before"]}, "regions": o["regions"], "sellers": {"months": o["sellers"]["months"], "list": o["sellers"]["listing"]}, "delay": c["reviews"]["delay_steps"], "survey": c["survey_timing"]["by_day"], "parts": c["reviews"]["parts"],
        "quality": q["checks"], "cube": load("cube"), "map": json.loads((ROOT / "templates/brazil.json").read_text()), "sim": {"defaults": {**DEFAULTS, "baseline_late": rule["olist"]["late"], "policy_late": rule["v1_model"]["late"]}, "scenarios": SCENARIOS},
    }


def compact(v):
    if isinstance(v, float):
        return round(v, 5)
    if isinstance(v, dict):
        return {k: compact(x) for k, x in v.items()}
    return [compact(x) for x in v] if isinstance(v, list) else v


def main() -> None:
    t = facts()
    (ROOT / "README.md").write_text(fill((ROOT / "templates/README.md").read_text(), t))
    (ROOT / "docs").mkdir(exist_ok=True)
    for d in DOCS:
        (ROOT / f"docs/{d}.md").write_text(fill((ROOT / f"templates/docs/{d}.md").read_text(), t))
    t["font"] = base64.b64encode((ROOT / "templates/archivo.woff2").read_bytes()).decode()
    html = (ROOT / "templates/index.html").read_text().replace("[[script]]", (ROOT / "templates/page.js").read_text())
    page = fill(html, t)
    data = json.dumps(compact(page_data()), separators=(",", ":"), allow_nan=False, ensure_ascii=False).replace("</", "<\\/")
    (ROOT / "site").mkdir(exist_ok=True)
    (ROOT / "site/index.html").write_text(page.replace("/*DATA*/null", data))


if __name__ == "__main__":
    main()

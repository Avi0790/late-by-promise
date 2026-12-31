"""python src/build.py  ->  README.md, docs/*.md and site/index.html. Every number in them comes from results/*.json."""

import base64
import json
import re
from datetime import date

from business import DEFAULTS, SCENARIOS, scenario
from db import ROOT
from decision import DEFAULTS as LIMITS
from registry import BENCHMARK, CANDIDATE, CURRENT, MODEL_ALONE, RECOMMENDED, ROLES, RULES, STORED

DOCS = ["executive-memo", "business-requirements", "analytical-audit", "methodology", "experiment-plan", "data-quality", "claims-audit"]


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


def span(ci, by: float = 1) -> str:
    """A range. Sizes only when both ends have one sign, signed values otherwise."""
    return "{:.1f} to {:.1f}".format(*sorted(abs(by * v) for v in ci)) if ci[0] * ci[1] > 0 else "{:+.1f} to {:+.1f}".format(*(by * v for v in ci))


def signed(v: dict, by: float = 1, d: int = 1) -> str:
    return f"{by * v['difference']:+.{d}f} ({by * v['ci'][0]:+.{d}f} to {by * v['ci'][1]:+.{d}f})"


WINDOW_KEYS = ("all", "early", "middle", "final")
ALIAS = {"cur": CURRENT, "rec": RECOMMENDED, "cand": CANDIDATE, "alone": MODEL_ALONE, "v1": BENCHMARK, "g1": "guard_1", "g2": "guard_2", "p2": "olist_plus_2", "p5": "olist_plus_5", "state": "state"}


def by_role(y: dict) -> dict:
    """Values by ROLE, such as [[rec.all.late]]. Texts name roles, so a new recommendation in the registry changes every document."""
    t, role = {}, {RECOMMENDED: "rec", CANDIDATE: "cand", MODEL_ALONE: "alone"}
    for w, table in y["tables"].items():
        row = {r["key"]: r for r in table}
        t[f"{w}.orders"], t[f"{w}.weeks"] = f"{y['windows'][w]['orders']:,}", str(y["windows"][w]["weeks"])
        for a, k in ALIAS.items():
            r, n = row[k], f"{a}.{w}"
            t |= {f"{a}.name": RULES[k]["name"], f"{a}.short": RULES[k]["short"], f"{n}.late": pct(r["late"]), f"{n}.days": f"{r['promised_days']:.1f}", f"{n}.extra": f"{r['extra']:.1f}", f"{n}.severe": pct(r["severe"]), f"{n}.pin": f"{r['pinball']:.2f}", f"{n}.late_ci": f"{pct(r['late_ci'][0])} to {pct(r['late_ci'][1])}",
                  f"{n}.sure": pct(r["draws_meeting_target"], 0), f"{n}.worst": pct(r["worst_month_late"]), f"{n}.states_worse": str(sum(x["change"] > 0 for x in r["states"])), f"{n}.states_n": str(len(r["states"]))}
    back = {v: k for k, v in ALIAS.items()}
    for a, windows in y["pairs"].items():
        for w, others in windows.items():
            for b, p in others.items():
                if b in back:
                    n = f"{role[a]}_vs_{back[b]}.{w}"
                    size = sorted(abs(v) for v in p["relative_late"]["ci"])
                    t |= {f"{n}.late": pp(p["late"]["difference"]), f"{n}.late_ci": span(p["late"]["ci"], 100), f"{n}.rel": pct(abs(p["relative_late"]["difference"]), 0), f"{n}.rel_ci": f"{pct(size[0], 0)} to {pct(size[1], 0)}", f"{n}.days": f"{abs(p['days']['difference']):.1f}", f"{n}.days_ci": span(p["days"]["ci"]), f"{n}.severe": pp(p["severe"]["difference"]), f"{n}.pin": f"{p['pinball']['difference']:+.2f}", f"{n}.pin_ci": "{:+.2f} to {:+.2f}".format(*p["pinball"]["ci"])}
    for w, items in y["transitions"].items():
        for x in items:
            n, m = f"{role[x['rule']]}.{w}", x["matrix"]
            t |= {f"{n}.cleared": f"{m['late_to_on_time']:,}", f"{n}.new_late": f"{m['on_time_to_late']:,}", f"{n}.still_late": f"{m['late_to_late']:,}", f"{n}.longer": pct(x["extended"], 0), f"{n}.shorter": pct(x["shortened"], 0), f"{n}.same": pct(x["unchanged"], 0), f"{n}.buffer": f"{x['buffer_after']:.1f}", f"{n}.buffer_before": f"{x['buffer_before']:.1f}", f"{n}.needless": pct(x["on_time_parcels_given_longer_dates"], 0), f"{n}.actual": f"{x['actual_days']:.1f}"}
    for a, regions in y["regions"].items():
        for r in regions:
            n = f"{role[a]}.{r['state']}"
            t |= {f"{n}.before": pct(r["late_before"]), f"{n}.after": pct(r["late_after"]), f"{n}.median": f"{r['median_extension']:.0f}", f"{n}.p90": f"{r['p90']:.0f}", f"{n}.over7": pct(r["over_7"], 0)}
        t[f"{role[a]}.n_test"] = str(sum(r["advice"] == "test" for r in regions))
        t[f"{role[a]}.region_table"] = rows([r["state"], f"{r['orders']:,}", pct(r["late_before"]), pct(r["late_after"]), signed(r["late_change"], 100), f"{100 * r['severe_change']['difference']:+.1f}", f"{r['median_extension']:.0f} / {r['p90']:.0f} / {r['p95']:.0f}", pct(r["over_7"], 0), pct(r["over_14"], 0), f"{r['advice'].capitalize()}: {r['reason']}"] for r in regions)
    return t


def evidence_tokens(v: dict) -> dict:
    temp = {x["days_in_alarm"]: x for x in v["temporary"]["rules"]}
    chosen = {p["period"]: p["chosen"] for p in v["periods"]}
    # The text says the number falls without the bad weeks and that no tried number is enough in the middle period.
    assert chosen["Without 15 January to 28 February"] == 2 and chosen["15 January to 28 February 2018"] is None and chosen["Without 12 February to 31 March 2018"] == 1, "the text on where the added days come from is out of date"
    t, a = {}, temp[5]["against_recommended"]
    for k, x in temp.items():
        t |= {f"temp{k}.{w}.{m}": pct(x[w]["late"]) if m == "late" else f"{x[w]['promised_days']:.1f}" for w in WINDOW_KEYS for m in ("late", "days")}
    share = v["temporary"]["share_in_alarm"]
    return t | {"alarm.on": pct(share["all"], 0), "alarm.off": pct(1 - share["all"], 0), "temp_vs_rec.late_ci": span(a["late"]["ci"], 100), "temp_vs_rec.days": f"{abs(a['days']['difference']):.1f}", "temp_vs_rec.days_ci": span(a["days"]["ci"]), "temp_vs_rec.pin": f"{a['pinball']['difference']:+.2f}", "temp_vs_rec.pin_ci": "{:+.2f} to {:+.2f}".format(*a["pinball"]["ci"]),
                "choice_table": rows([p["period"], f"{p['orders']:,}", *(pct(p["late"][k]) for k in ("0", "1", "2", "3", "5")), f"+{p['chosen']}" if p["chosen"] else "none eligible"] for p in v["periods"])}


def facts() -> dict:
    f, p, o, c, y, q, e = (load(n) for n in ("findings", "promise", "operations", "customers", "policy", "quality", "experiments"))
    who = {x["situation"]: x for x in f["sql"]["02_who_was_late"]["rows"]}
    pay = {x["result"]: x for x in f["sql"]["08_payment_match"]["rows"]}
    s, r, rv, sl, sd, rg = c["survey_timing"], c["repeat"], c["reviews"], o["sellers"], o["slowdown"], o["regions"]
    one = p["checks"]["without_one_month"].values()
    fc, due = sl["forward_check"], sd["by_promised_date"]
    route = {x["name"]: x for x in rg["route_type"]}
    table, pr, sens, guard = {x["key"]: x for x in y["tables"]["all"]}, y["pairs"], y["sensitivity"], y["guard"]
    money = {k: scenario({**DEFAULTS, "baseline_late": table[CURRENT]["late"], "policy_late": table[k]["late"], "implementation_cost": RULES[k]["build_cost"], "running_cost_per_month": RULES[k]["running_cost"]}) for k in (RECOMMENDED, CANDIDATE)}
    rec, cand = money[RECOMMENDED], money[CANDIDATE]
    # Sentences in the documents that depend on a result. The build stops if the result no longer supports them.
    lead = pr[CANDIDATE]["all"][RECOMMENDED]
    assert pr[RECOMMENDED]["all"][CURRENT]["late"]["ci"][1] < 0 and table[RECOMMENDED]["late"] <= y["settings"]["target_late_rate"], "the recommended rule no longer meets the target"
    assert table[MODEL_ALONE]["late"] > table[CURRENT]["late"], "the model alone is no longer worse overall"
    assert lead["late"]["ci"][0] < 0 < lead["late"]["ci"][1], "the two leading rules now differ in late orders"
    assert lead["pinball"]["ci"][1] < 0, "the model no longer wins on pinball loss"
    assert rec["first_year_result"] > 0 > cand["first_year_result"], "the money example tells another story now"
    without = [v["late"] for v in sens[f"{RECOMMENDED}/{CURRENT}"]["without_one_month"].values()]
    name = lambda k: f"**{RULES[k]['name']}**" if k in (RECOMMENDED, CANDIDATE) else RULES[k]["name"]
    return by_role(y) | {
        "orders": f"{f['orders']:,}", "late": pct(f["late_rate"]), "late_upper": pct(f["late_rate_upper"]), "never": f"{f['never_recorded']:,}", "one_in": str(round(1 / f["late_rate"])), "promised": f"{f['avg_promised']:.1f}", "actual": f"{f['avg_actual']:.1f}", "promised0": f"{f['avg_promised']:.0f}", "actual0": f"{f['avg_actual']:.0f}", "slack": f"{f['avg_promised'] - f['avg_actual']:.0f}",
        "aug_n": f"{int(f['august']['orders']):,}", "aug_late": pct(f["august"]["late_rate"]), "seller_share": pct(who["late handover"]["share_of_late_orders"], 0), "after_share": pct(who["late after timely handover"]["share_of_late_orders"], 0), "covers": pct(who["late handover"]["share_where_handover_overrun_covers_the_delay"], 0), "unattr": str(who["cannot be attributed"]["late_orders"]),
        # rules
        "target": pct(y["settings"]["target_late_rate"], 0), "frozen_days": str(y["settings"]["added_days"]), "pilot_days": str(y["pilot_added_days"]), "cap": str(y["settings"]["extension_cap"]), "extra": str(y["settings"]["second"]["extra_days"]), **{f"{n}_actual": f"{y['actual_day_percentiles'][k]:.0f}" for n, k in (("median", "0.5"), ("p90", "0.9"), ("p95", "0.95"), ("p99", "0.99"))},
        "calm_rec": pp(sens[f"{RECOMMENDED}/{CURRENT}"]["without_disruptions"]["late"]), "calm_cand": pp(sens[f"{CANDIDATE}/{CURRENT}"]["without_disruptions"]["late"]), "block8": "{:+.2f} to {:+.2f}".format(*sens[f"{CANDIDATE}/{RECOMMENDED}"]["by_block_length"]["8"]["pinball"]["ci"]), "month_lo": pp(max(without)), "month_hi": pp(min(without)),
        "guard_all": f"{guard['all']['pinball']['difference']:+.2f}", "guard_all_ci": "{:+.2f} to {:+.2f}".format(*guard["all"]["pinball"]["ci"]), "guard_fin": f"{guard['final']['pinball']['difference']:+.2f}", "guard_fin_ci": "{:+.2f} to {:+.2f}".format(*guard["final"]["pinball"]["ci"]), "mar_w": pct(guard["march"]["guard_2_off"]["late"]), "mar_p": pct(guard["march"]["guard_2"]["late"]), "oth_w": pct(guard["other"]["guard_2_off"]["late"]), "oth_p": pct(guard["other"]["guard_2"]["late"]),
        "alarm_from": day(min(m["monday"] for m in y["monitor"] if m["alarm"] and m["monday"] >= "2017-11-01")), "alarm_to": day(max(m["monday"] for m in y["monitor"] if m["alarm"])), "band_got": pct(y["interval_10_90"]["got"]), "limit_link": f"{o['limit_and_promise']['days_per_day']:.1f}", "limit_n": f"{o['limit_and_promise']['orders']:,}", "limit_r2": f"{o['limit_and_promise']['r2_without']:.2f} to {o['limit_and_promise']['r2_with']:.2f}", "cross": pct(p["checks"]["orders_with_quantile_crossing_before_repair"]), "cross_max": f"{p['checks']['largest_crossing_days']:.0f}",
        **{f"rule_table_{w}": rows([name(x["key"]), f"{x['promised_days']:.1f}", f"{x['extra']:+.1f}", pct(x["late"]), f"{100 * x['late_ci'][0]:.1f} to {pct(x['late_ci'][1])}", pct(x["severe"]), f"{x['pinball']:.2f}", pct(x["worst_month_late"]), RULES[x["key"]]["effort"]] for x in y["tables"][w]) for w in WINDOW_KEYS},
        "short_table": rows([name(k), f"{table[k]['promised_days']:.1f}", *(pct(next(x for x in y["tables"][w] if x["key"] == k)["late"]) for w in WINDOW_KEYS), RULES[k]["effort"]] for k in (CURRENT, "olist_plus_2", RECOMMENDED, CANDIDATE, MODEL_ALONE)),
        "pair_table": rows([RULES[a]["name"], RULES[b]["name"], signed(v["late"], 100), signed(v["relative_late"], 100, 0), signed(v["days"]), signed(v["severe"], 100), signed(v["pinball"], 1, 2)] for a in (RECOMMENDED, CANDIDATE, MODEL_ALONE) for b, v in pr[a]["all"].items() if b in (CURRENT, "olist_plus_1", "olist_plus_2", RECOMMENDED, "olist_plus_5", CANDIDATE, "olist_by_state", "state", "route")),
        "cap_table": rows(["no cap" if x["cap"] is None else f"{x['cap']} days", f"{x['promised_days']:.1f}", pct(x["late"]), pct(x["severe"]), f"{x['pinball']:.2f}"] for x in y["caps"]), "register_table": rows([v["name"], ROLES[v["role"]], v["effort"], f"{v['build_cost']:,} / {v['running_cost']:,}", "yes" if v["checkout_safe"] else "doubtful"] for v in RULES.values()),
        **evidence_tokens(y["pilot_evidence"]),
        # hindsight
        "saved": f"{p['days_saved']:.1f}", "h_lo": f"{p['days_saved_ci'][0]:.1f}", "h_hi": f"{p['days_saved_ci'][1]:.1f}", "h_days": f"{p['days_at_olist_late_rate']['model']:.1f}", "h_olist": f"{p['olist']['days']:.1f}", "h_late": pct(p["olist"]["late"]), "one_lo": f"{min(one):.1f}", "one_hi": f"{max(one):.1f}", "nobuffer": f"{p['checks']['without_olists_strike_buffer']:.1f}",
        # money: everything except the late rates is an assumption
        **{f"{a}.money.{m}": f"{abs(x[v]):,.0f}" for a, x in (("rec", rec), ("cand", cand)) for m, v in (("saved", "avoided_cost"), ("first", "first_year_result"), ("relabeled", "relabeled_orders"), ("even", "break_even_cost_per_late_order"))}, "rec.money.sales": pct(abs(rec["break_even_sales_change"])), "rec.build": f"{RULES[RECOMMENDED]['build_cost']:,}", "cand.first_cost": f"{RULES[CANDIDATE]['build_cost'] + 12 * RULES[CANDIDATE]['running_cost']:,}", "bz_cost": f"{DEFAULTS['support_cost'] + DEFAULTS['compensation_cost'] + DEFAULTS['other_cost']:.0f}", "bz_real": pct(DEFAULTS["realization"], 0), "bz_orders": f"{DEFAULTS['orders_per_month']:,}", "bz_margin": f"{DEFAULTS['margin_per_order']:.0f}",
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
        "xa_base": pct(e["survey"]["baseline_low_score"], 0), "xa_n": f"{e['survey']['options'][2]['answers_per_arm']:,}", "xa_assigned": f"{e['survey']['options'][2]['assigned_if_60_percent_answer']:,}", "xa_effect": pp(e["survey"]["options"][2]["smallest_effect"], 0), "xa_months": f"{e['survey']['options'][2]['months_at_recent_volume']:.1f}", "xa_power": pct(e["survey"]["simulated"]["power"], 0), "xa_false": pct(e["survey"]["simulated"]["false_alarms"]), "xa_month_n": f"{e['survey']['eligible_per_month']['april_to_july_2018']:.0f}",
        "xa_table": rows([f"{100 * v['smallest_effect']:.0f} points", f"{v['answers_per_arm']:,}", f"{v['assigned_if_80_percent_answer']:,}", f"{v['assigned_if_60_percent_answer']:,}", f"{v['assigned_if_40_percent_answer']:,}", f"{v['months_at_recent_volume']:.1f}"] for v in e["survey"]["options"]), "xa_bounds": rows([pct(v["answer_control"], 0), pct(v["answer_treated"], 0), f"{100 * v['among_those_who_answer']:+.0f}", f"{100 * v['lowest']:+.0f} to {100 * v['highest']:+.0f}"] for v in e["survey"]["missing_answers"]),
        "xb_table": rows([f"{100 * v['smallest_effect']:.1f} points", f"{v['orders_per_arm']:,}", f"{v['customers_per_arm']:,}", f"{v['weeks']:.1f}"] for v in e["promise"]["options"]), "xb_conv": rows([pct(v["assumed_conversion"], 0), f"{pct(v['relative_margin'], 0)} of it ({pct(v['margin'], 2)})", f"{v['visitors_per_arm']:,}"] for v in e["promise"]["conversion_guardrail"]), "xb_n": f"{e['promise']['options'][1]['orders_per_arm']:,}", "xb_weeks": f"{e['promise']['options'][1]['weeks']:.0f}", "xb_week_n": f"{e['promise']['orders_per_week']:,.0f}",
        "xb_opc": f"{e['promise']['clustering']['orders_per_customer']:.2f}", "xb_icc": f"{e['promise']['clustering']['correlation']:.2f}", "xb_deff": f"{e['promise']['clustering']['design_effect']:.3f}", "xb_looks": ", ".join(f"{v:.2f}" for v in e["promise"]["looks"]["limits"]), "xb_look_factor": pct(e["promise"]["looks"]["size_factor"] - 1), "xb_power": pct(e["promise"]["replayed"]["power"], 0),
    }


def fill(text: str, t: dict) -> str:
    for k, v in t.items():
        text = text.replace(f"[[{k}]]", v)
    if left := re.findall(r"\[\[[\w.]+\]\]", text):
        raise SystemExit(f"no value for {left}")
    return text


def page_data() -> dict:
    f, p, o, c, y, q = (load(n) for n in ("findings", "promise", "operations", "customers", "policy", "quality"))
    keep = ("key", "orders", "promised_days", "extra", "extra_ci", "days_late_when_late", "late", "late_ci", "severe", "severe_ci", "pinball", "worst_month", "worst_month_late", "draws_meeting_target", "states")
    tables = {w: [{**{k: r[k] for k in keep}, "months": [[m["month"], m["late"], m["promised_days"]] for m in r["months"]]} for r in y["tables"][w]] for w in WINDOW_KEYS}
    now = {r["key"]: r for r in y["tables"]["all"]}
    start = {**DEFAULTS, "baseline_late": now[CURRENT]["late"], "policy_late": now[RECOMMENDED]["late"], "implementation_cost": RULES[RECOMMENDED]["build_cost"], "running_cost_per_month": RULES[RECOMMENDED]["running_cost"]}
    return {
        "roles": {"current": CURRENT, "recommended": RECOMMENDED, "candidate": CANDIDATE, "alone": MODEL_ALONE, "stored": STORED}, "register": {k: {**v, "purpose": ROLES[v["role"]]} for k, v in RULES.items()}, "tables": tables, "windows": y["windows"], "limits": LIMITS,
        "transitions": y["transitions"], "percentiles": y["actual_day_percentiles"], "stateRules": y["regions"], "hist": f["sql"]["10_arrival_vs_promise"]["rows"], "curves": p["curves"], "olist": p["olist"], "monitor": y["monitor"],
        "evidence": y["pilot_evidence"], "slow": {k: o["slowdown"][k] for k in ("before", "slow", "groups", "weekly_by_promised_date")} | {"ifMoved": o["slowdown"]["late_if_parcels_moved_as_before"], "ifPromised": o["slowdown"]["late_if_promises_as_long_as_before"]}, "regions": {k: o["regions"][k] for k in ("states", "distance")}, "sellers": {"months": o["sellers"]["months"], "list": o["sellers"]["listing"]}, "delay": c["reviews"]["delay_steps"], "survey": c["survey_timing"]["by_day"],
        "quality": q["checks"], "cube": load("cube"), "map": json.loads((ROOT / "templates/brazil.json").read_text()), "sim": {"defaults": start, "scenarios": SCENARIOS},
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

"""python src/quality.py  ->  results/quality.json: every known data problem, how many rows, what was done, and whether it matters."""

from __future__ import annotations

from db import connect, frame, write_json

T = "mart.delivery"
# name, rows affected, rows it is a share of, what is done, severity, and (where it can be tested) a filter that removes the affected orders
CHECKS = [
    ("Recorded deliveries almost stop after 31 August 2018", "SELECT count(*) FROM mart.delivery_all WHERE purchased_at >= '2018-08-01'", "SELECT count(*) FROM mart.delivery_all", "Orders bought in August are left out of the analysis. Slow ones are missing, so the month looks better than it was.", "High", None),
    ("Shipped, promise passed, no delivery ever recorded", "SELECT count(*) FROM mart.never_recorded", "SELECT count(*) + (SELECT count(*) FROM mart.never_recorded) FROM mart.delivery", "Left out of the main late rate, because no arrival is known. An upper late rate counts them as late.", "High", None),
    ("Canceled or unavailable orders", "SELECT count(*) FROM clean.orders WHERE status IN ('canceled','unavailable') AND purchased_at >= '2017-01-01' AND purchased_at < '2018-08-01'", "SELECT count(*) FROM clean.orders WHERE purchased_at >= '2017-01-01' AND purchased_at < '2018-08-01'", "Left out. Results describe delivered orders only. Some may have been canceled because they were slow, and that cannot be seen.", "Medium", None),
    ("Orders with several sellers", f"SELECT count(*) FROM {T} WHERE multi_seller", f"SELECT count(*) FROM {T}", "Kept. The source has one handover time per order, so no seller is held responsible. Seller results use one-seller orders.", "Medium", "NOT multi_seller"),
    ("Handed to the carrier before payment was approved", f"SELECT count(*) FROM {T} WHERE handover_before_approval", f"SELECT count(*) FROM {T}", "Kept. Approval time is not used in any result or model.", "Low", "NOT handover_before_approval"),
    ("Delivered before it was handed over", f"SELECT count(*) FROM {T} WHERE delivery_before_handover", f"SELECT count(*) FROM {T}", "Kept for late rates. Late ones are marked 'cannot be attributed'.", "Low", "NOT delivery_before_handover"),
    ("No handover time", f"SELECT count(*) FROM {T} WHERE handed_over_at IS NULL", f"SELECT count(*) FROM {T}", "Kept for late rates, left out of handover rates.", "Low", "handed_over_at IS NOT NULL"),
    ("Distance unknown (postcode not in the map file)", f"SELECT count(*) FROM {T} WHERE distance_km IS NULL", f"SELECT count(*) FROM {T}", "Kept. The model accepts missing values. Left out of distance bands.", "Low", "distance_km IS NOT NULL"),
    ("Product category unknown", f"SELECT count(*) FROM {T} WHERE category = 'unknown'", f"SELECT count(*) FROM {T}", "Kept under 'unknown'.", "Low", "category <> 'unknown'"),
    ("No review", f"SELECT count(*) FROM {T} WHERE score IS NULL", f"SELECT count(*) FROM {T}", "Left out of review results. Late orders lack a review more often.", "Low", "score IS NOT NULL"),
    ("More than one review for an order", f"SELECT count(*) FROM {T} JOIN (SELECT order_id FROM raw.reviews GROUP BY 1 HAVING count(*) > 1) r USING (order_id)", f"SELECT count(*) FROM {T}", "The first answer is used: it is closest to the delivery.", "Low", "order_id NOT IN (SELECT order_id FROM raw.reviews GROUP BY 1 HAVING count(*) > 1)"),
    ("Orders without items", "SELECT count(*) FROM clean.orders o WHERE NOT EXISTS (SELECT 1 FROM clean.items i WHERE i.order_id = o.order_id)", "SELECT count(*) FROM clean.orders", "Cannot be analyzed. None of them has the status 'delivered'.", "Low", None),
    ("Review score but no survey date", f"SELECT count(*) FROM {T} WHERE score IS NOT NULL AND survey_sent_on IS NULL", f"SELECT count(*) FROM {T} WHERE score IS NOT NULL", "Nothing to do.", "None", None),
]


def main() -> None:
    q = """SELECT avg(is_late::int) AS late_rate, avg(promised_days) AS promised_days, avg(actual_days) AS actual_days, avg((score <= 2)::int) FILTER (WHERE is_late) AS low_score_late, avg((score <= 2)::int) FILTER (WHERE NOT is_late) AS low_score_on_time FROM mart.delivery WHERE """
    with connect() as c:
        base = frame(c, q + "true").iloc[0].to_dict()
        rows = []
        for name, n, of, done, severity, keep in CHECKS:
            k, total = c.execute(n).fetchone()[0], c.execute(of).fetchone()[0]
            without = frame(c, q + keep).iloc[0].to_dict() if keep else None
            change = max(abs(without[m] - base[m]) for m in ("late_rate", "low_score_late", "low_score_on_time")) if without else None
            rows.append({"problem": name, "rows": k, "share": k / total, "handling": done, "severity": severity, "late_rate_without": without and without["late_rate"], "largest_change": change, "status": "tested: no result moves by more than half a percentage point" if change is not None and change < 0.005 else "tested: changes a result" if change is not None else "handled by the rule described"})
        never_delivered = c.execute("SELECT count(*) FROM clean.orders o WHERE status = 'delivered' AND NOT EXISTS (SELECT 1 FROM clean.items i WHERE i.order_id = o.order_id)").fetchone()[0]
        assert never_delivered == 0
    write_json("quality", {"base": base, "checks": rows})
    for r in rows:
        print(f"{r['rows']:>7} {r['share']:.2%}  {r['problem']}  {r['largest_change']}")


if __name__ == "__main__":
    main()

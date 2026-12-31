"""python src/cube.py  ->  results/cube.json: sums by month, customer state and seller state for the page's filters.

The page adds these sums up for any filter and divides at the end, so averages and rates are exact. Medians and
percentiles cannot be rebuilt from sums, so the page does not show any.
"""

from db import connect, frame, write_json
from registry import STORED

FIELDS = ["orders", "late", "severe", "promised", "actual", "handled", "handling", "transit", "attributable", "missed", "reviews", "low", "late_reviews", "low_late", "tested", *(f"{k}__{m}" for k in STORED for m in ("days", "late", "severe"))]
SQL = f"""SELECT to_char(month, 'YYYY-MM') AS m, customer_state AS c, seller_state AS s, count(*), count(*) FILTER (WHERE is_late), count(*) FILTER (WHERE days_late > 7), sum(promised_days), sum(actual_days),
 count(*) FILTER (WHERE handed_over_at IS NOT NULL), round(coalesce(sum(handling_days), 0), 1), round(coalesce(sum(transit_days), 0), 1), count(seller_missed_limit), count(*) FILTER (WHERE seller_missed_limit),
 count(score), count(*) FILTER (WHERE score <= 2), count(score) FILTER (WHERE is_late), count(*) FILTER (WHERE score <= 2 AND is_late),
 count({STORED[0]}), {", ".join(f"coalesce(sum({k}), 0), count(*) FILTER (WHERE actual_days > {k}), count(*) FILTER (WHERE actual_days - {k} > 7)" for k in STORED)}
FROM mart.delivery LEFT JOIN mart.policy_order USING (order_id) GROUP BY 1, 2, 3 ORDER BY 1, 2, 3"""


def main() -> None:
    with connect() as c:
        t = frame(c, SQL)
    months, cust, sell = (sorted(t[k].unique()) for k in ("m", "c", "s"))
    rows = [[months.index(r[0]), cust.index(r[1]), sell.index(r[2]), *(int(v) if float(v).is_integer() else round(float(v), 1) for v in r[3:])] for r in t.itertuples(index=False)]
    write_json("cube", {"fields": FIELDS, "months": months, "customer_states": cust, "seller_states": sell, "rows": [",".join(map(str, r)) for r in rows]})
    print(len(rows), "rows")


if __name__ == "__main__":
    main()

"""python src/findings.py  ->  results/findings.json: headline numbers and the result of every file in sql/analyses."""

from __future__ import annotations

from db import ROOT, connect, frame, write_json


def main() -> None:
    with connect() as conn:
        d = frame(conn, "SELECT * FROM mart.delivery")
        never = conn.execute("SELECT count(*) FROM mart.never_recorded").fetchone()[0]
        d["is_late"] = d.is_late.astype(bool)
        aug = frame(conn, "SELECT count(*) AS orders, avg(is_late::int) AS late_rate FROM mart.delivery_all WHERE purchased_at >= '2018-08-01'").iloc[0].to_dict()
        out = {"orders": len(d), "late_rate": d.is_late.mean(), "late_orders": int(d.is_late.sum()), "avg_promised": d.promised_days.mean(), "avg_actual": d.actual_days.mean(), "people": int(d.person_id.nunique()),
               "never_recorded": never, "late_rate_upper": (d.is_late.sum() + never) / (len(d) + never), "august": aug, "sql": {}}
        for f in sorted((ROOT / "sql/analyses").glob("*.sql")):
            t = f.read_text()
            head = [line[3:].split(": ", 1)[1] for line in t.splitlines()[:2]]
            out["sql"][f.stem] = {"question": head[0], "limit": head[1], "rows": frame(conn, t).to_dict("records")}
    write_json("findings", out)
    print({k: v for k, v in out.items() if k != "sql"})


if __name__ == "__main__":
    main()

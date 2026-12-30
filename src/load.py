"""python src/load.py  ->  downloads Olist's published CSV files and builds the PostgreSQL tables."""

from __future__ import annotations

import csv
import subprocess
from pathlib import Path

from db import ROOT, connect

SOURCE = "https://github.com/olist/work-at-olist-data.git"
COMMIT = "d9e49802f3e92d09ee94ab9ccc5e457f207a8959"  # pinned, so everyone gets the same data
DATA = ROOT / "data" / "olist"
TABLES = {"orders": "olist_orders_dataset", "items": "olist_order_items_dataset", "payments": "olist_order_payments_dataset", "reviews": "olist_order_reviews_dataset", "customers": "olist_customers_dataset",
          "sellers": "olist_sellers_dataset", "products": "olist_products_dataset", "geolocation": "olist_geolocation_dataset", "category_names": "product_category_name_translation"}


def download() -> Path:
    if not (DATA / ".git").exists():
        DATA.parent.mkdir(exist_ok=True)
        subprocess.run(["git", "clone", "-q", SOURCE, str(DATA)], check=True)
    subprocess.run(["git", "-C", str(DATA), "checkout", "-q", COMMIT], check=True)
    return DATA / "datasets"


def load_raw(conn, folder: Path) -> dict[str, int]:
    """Every column as text, exactly as published. Cleaning happens in SQL, where it can be read."""
    conn.execute("DROP SCHEMA IF EXISTS raw CASCADE; CREATE SCHEMA raw")
    counts = {}
    for table, name in TABLES.items():
        with (folder / f"{name}.csv").open(newline="", encoding="utf-8-sig") as f:
            rows = csv.reader(f)
            cols = next(rows)
            conn.execute(f"CREATE TABLE raw.{table} ({', '.join(f'{c} text' for c in cols)})")
            n = 0
            with conn.cursor() as cur, cur.copy(f"COPY raw.{table} FROM STDIN") as cp:
                for r in rows:
                    cp.write_row([v if v != "" else None for v in r])
                    n += 1
            counts[table] = n
    return counts


if __name__ == "__main__":
    with connect() as c:
        print(load_raw(c, download()))
        for f in sorted((ROOT / "sql").glob("*.sql")):
            c.execute(f.read_text())
        print("orders analyzed:", c.execute("SELECT count(*) FROM mart.delivery").fetchone()[0])

import json
import math
import os
from pathlib import Path

import pandas as pd
import psycopg

ROOT = Path(__file__).resolve().parents[1]


def connect() -> psycopg.Connection:
    return psycopg.connect(os.environ.get("OLIST_DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/olist"))


def frame(conn: psycopg.Connection, sql: str, params=None) -> pd.DataFrame:
    with conn.cursor() as cur:
        cur.execute(sql, params)
        df = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
        for c in cur.description:
            if c.type_code == 1700:
                df[c.name] = df[c.name].astype(float)
    return df


def clean(v):
    """Plain JSON values only. NaN and infinity are not JSON, so they become null."""
    if isinstance(v, dict):
        return {str(k): clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [clean(x) for x in v]
    if hasattr(v, "item"):
        v = v.item()
    if v is None or isinstance(v, (str, bool, int)):
        return v
    if isinstance(v, float):
        return v if math.isfinite(v) else None
    return None if v is pd.NaT else str(v)


def write_json(name: str, value) -> None:
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / f"results/{name}.json").write_text(json.dumps(clean(value), indent=1, allow_nan=False, ensure_ascii=False) + "\n")

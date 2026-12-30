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

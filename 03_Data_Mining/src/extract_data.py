"""Export FinancialDW extracts to Parquet for Data Science work.

Usage (after restoring FinancialDW in SQL Server):
    setx BIDM_SQL_SERVER "localhost"          (Windows, once)
    python src/extract_data.py customer
    python src/extract_data.py fraud

Connection uses Windows authentication; no password is stored in code.
Set BIDM_SQL_SERVER to your instance name if it is not localhost.
"""
import os
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parents[1]
QUERIES = {
    "customer": ("sql/02_customer_mart.sql", "data/customer_mart.parquet"),
    "fraud": ("sql/03_fraud_extract.sql", "data/fraud_labeled.parquet"),
}


def engine():
    server = os.environ.get("BIDM_SQL_SERVER", "localhost")
    url = (
        f"mssql+pyodbc://@{server}/FinancialDW"
        "?driver=ODBC+Driver+18+for+SQL+Server&trusted_connection=yes"
        "&TrustServerCertificate=yes"
    )
    return create_engine(url)


def main(kind: str) -> None:
    sql_path, out_path = QUERIES[kind]
    query = (ROOT / sql_path).read_text(encoding="utf-8")
    query = query.replace("USE FinancialDW;", "").replace("GO", "")
    out = ROOT / out_path
    out.parent.mkdir(parents=True, exist_ok=True)
    print(f"Exporting {kind} -> {out}")
    chunks = pd.read_sql(query, engine(), chunksize=500_000)
    frames, total = [], 0
    for chunk in chunks:
        frames.append(chunk)
        total += len(chunk)
        print(f"  {total:,} rows")
    pd.concat(frames, ignore_index=True).to_parquet(out, index=False)
    print(f"Done: {total:,} rows saved.")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in QUERIES:
        raise SystemExit("Usage: python src/extract_data.py [customer|fraud]")
    main(sys.argv[1])

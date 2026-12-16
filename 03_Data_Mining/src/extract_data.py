"""Export FinancialDW extracts to Parquet for Data Science work.

Usage (after restoring FinancialDW in SQL Server):
    $env:BIDM_SQL_SERVER = ".\\SQLEXPRESS"   (PowerShell, optional)
    python src/extract_data.py customer
    python src/extract_data.py fraud

Connection uses Windows authentication; no password is stored in code.
Defaults to `.\\SQLEXPRESS` and auto-detects ODBC Driver 18 or 17 for SQL Server.
"""
import os
import re
import sys
from pathlib import Path

import pandas as pd
import pyodbc
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parents[1]
QUERIES = {
    "customer": ("sql/02_customer_mart.sql", "data/customer_mart.parquet"),
    "fraud": ("sql/03_fraud_extract.sql", "data/fraud_labeled.parquet"),
}


def pick_odbc_driver() -> str:
    installed = set(pyodbc.drivers())
    for candidate in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "SQL Server"):
        if candidate in installed:
            return candidate
    raise RuntimeError(f"No SQL Server ODBC driver found. Installed drivers: {sorted(installed)}")


def engine():
    server = os.environ.get("BIDM_SQL_SERVER", r".\SQLEXPRESS")
    driver = pick_odbc_driver().replace(" ", "+")
    url = (
        f"mssql+pyodbc://@{server}/FinancialDW"
        f"?driver={driver}&trusted_connection=yes&TrustServerCertificate=yes"
    )
    return create_engine(url)


def main(kind: str) -> None:
    sql_path, out_path = QUERIES[kind]
    query = (ROOT / sql_path).read_text(encoding="utf-8")
    query = re.sub(r"^\s*(USE\s+[^\r\n;]+;?|GO)\s*$", "", query, flags=re.IGNORECASE | re.MULTILINE)
    out = ROOT / out_path
    out.parent.mkdir(parents=True, exist_ok=True)
    print(f"Exporting {kind} -> {out}", flush=True)
    chunks = pd.read_sql(query, engine(), chunksize=500_000)
    frames, total = [], 0
    for chunk in chunks:
        frames.append(chunk)
        total += len(chunk)
        print(f"  {total:,} rows", flush=True)
    pd.concat(frames, ignore_index=True).to_parquet(out, index=False)
    print(f"Done: {total:,} rows saved.", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in QUERIES:
        raise SystemExit("Usage: python src/extract_data.py [customer|fraud]")
    main(sys.argv[1])

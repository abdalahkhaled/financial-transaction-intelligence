"""
Export lightweight pre-aggregated Parquet & JSON snapshots from FinancialDW.gold
into 04_Dashboards/cache/ so the Streamlit dashboard runs both locally (live SQL)
and on Streamlit Community Cloud (Cloud Snapshot fallback).

Usage:
    python build_cache.py
"""

import json
import os
from contextlib import closing
from pathlib import Path

import pandas as pd
import pyodbc

SERVER = os.environ.get("BIDM_SQL_SERVER", r".\SQLEXPRESS")
CONN_STR = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    f"SERVER={SERVER};"
    "DATABASE=FinancialDW;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

CACHE_DIR = Path(__file__).resolve().parent / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def run_query(conn, sql: str) -> pd.DataFrame:
    with closing(conn.cursor()) as cur:
        cur.execute(sql)
        cols = [c[0] for c in cur.description]
        rows = [tuple(r) for r in cur.fetchall()]
    return pd.DataFrame.from_records(rows, columns=cols, coerce_float=True)


def save_parquet(df: pd.DataFrame, name: str) -> None:
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].astype(str)
    out = CACHE_DIR / f"{name}.parquet"
    df.to_parquet(out, index=False, compression="zstd")
    print(f"  saved {out.name:<32} {len(df):>8,} rows  ({out.stat().st_size / 1024:>7.1f} KB)", flush=True)


def needs(name: str) -> bool:
    return not (CACHE_DIR / f"{name}.parquet").is_file()


def main():
    print(f"Connecting to {SERVER} / FinancialDW...", flush=True)
    with closing(pyodbc.connect(CONN_STR, timeout=30)) as conn:
        if needs("snap_cube"):
            print("[1/9] Exporting snap_cube...", flush=True)
            save_parquet(run_query(conn, """
            SELECT
                d.[year], d.[month], f.use_chip, c.card_type, f.fraud_status,
                COUNT(*) AS tx_count,
                SUM(f.amount) AS net_volume,
                SUM(CASE WHEN f.amount > 0 THEN f.amount ELSE 0 END) AS gross_sales,
                SUM(CASE WHEN f.amount < 0 THEN f.amount ELSE 0 END) AS total_refunds,
                SUM(CASE WHEN f.is_refund = 0 THEN f.amount ELSE 0 END) AS purchase_sum,
                SUM(CASE WHEN f.is_refund = 0 THEN 1 ELSE 0 END) AS purchase_count,
                SUM(CASE WHEN f.is_refund = 1 THEN 1 ELSE 0 END) AS refund_count,
                SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_cases,
                SUM(CASE WHEN f.is_fraud IS NOT NULL THEN 1 ELSE 0 END) AS labeled_count,
                SUM(CASE WHEN f.is_fraud = 1 THEN f.amount ELSE 0 END) AS fraud_loss,
                SUM(CASE WHEN f.is_fraud = 0 THEN f.amount ELSE 0 END) AS legit_amt_sum,
                SUM(CASE WHEN f.is_fraud = 0 THEN 1 ELSE 0 END) AS legit_count
            FROM gold.Fact_Transactions f WITH (NOLOCK)
            JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
            JOIN gold.Dim_Card c WITH (NOLOCK) ON f.card_key = c.card_key
            GROUP BY d.[year], d.[month], f.use_chip, c.card_type, f.fraud_status
        """), "snap_cube")

        if needs("snap_mcc"):
            print("[2/9] Exporting snap_mcc...", flush=True)
            save_parquet(run_query(conn, """
            SELECT
                d.[year], d.[quarter], f.use_chip, c.card_type, f.fraud_status,
                m.mcc_description,
                COUNT(*) AS tx_count,
                SUM(CASE WHEN f.is_refund = 0 THEN f.amount ELSE 0 END) AS sales_amt,
                SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_cases,
                SUM(CASE WHEN f.is_fraud IS NOT NULL THEN 1 ELSE 0 END) AS labeled_count
            FROM gold.Fact_Transactions f WITH (NOLOCK)
            JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
            JOIN gold.Dim_Card c WITH (NOLOCK) ON f.card_key = c.card_key
            JOIN gold.Dim_Merchant m WITH (NOLOCK) ON f.merchant_key = m.merchant_key
            GROUP BY d.[year], d.[quarter], f.use_chip, c.card_type, f.fraud_status, m.mcc_description
        """), "snap_mcc")

        if needs("snap_heatmap"):
            print("[3/9] Exporting snap_heatmap...", flush=True)
            save_parquet(run_query(conn, """
            SELECT
                d.[year], d.[quarter], f.use_chip, c.card_type, f.fraud_status,
                d.day_of_week, f.transaction_hour,
                SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_cases,
                SUM(CASE WHEN f.is_fraud IS NOT NULL THEN 1 ELSE 0 END) AS labeled_count
            FROM gold.Fact_Transactions f WITH (NOLOCK)
            JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
            JOIN gold.Dim_Card c WITH (NOLOCK) ON f.card_key = c.card_key
            WHERE f.is_fraud IS NOT NULL
            GROUP BY d.[year], d.[quarter], f.use_chip, c.card_type, f.fraud_status, d.day_of_week, f.transaction_hour
        """), "snap_heatmap")

        if needs("snap_errors"):
            print("[4/9] Exporting snap_errors...", flush=True)
            save_parquet(run_query(conn, """
            SELECT
                d.[year], d.[quarter], f.use_chip, c.card_type, f.fraud_status,
                f.errors,
                COUNT(*) AS error_count
            FROM gold.Fact_Transactions f WITH (NOLOCK)
            JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
            JOIN gold.Dim_Card c WITH (NOLOCK) ON f.card_key = c.card_key
            WHERE f.errors <> 'No Error' AND f.errors IS NOT NULL AND f.errors <> ''
            GROUP BY d.[year], d.[quarter], f.use_chip, c.card_type, f.fraud_status, f.errors
        """), "snap_errors")

        if needs("snap_audit_top"):
            print("[4b/9] Exporting snap_audit_top...", flush=True)
            save_parquet(run_query(conn, """
            WITH ranked AS (
                SELECT
                    d.[year], d.[month], d.[quarter], f.use_chip, c.card_type, f.fraud_status,
                    f.transaction_id, f.amount, f.transaction_hour, f.errors, m.mcc_description,
                    ROW_NUMBER() OVER (PARTITION BY d.[year], f.use_chip ORDER BY f.amount DESC) AS rn
                FROM gold.Fact_Transactions f WITH (NOLOCK)
                JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
                JOIN gold.Dim_Card c WITH (NOLOCK) ON f.card_key = c.card_key
                JOIN gold.Dim_Merchant m WITH (NOLOCK) ON f.merchant_key = m.merchant_key
                WHERE f.is_fraud = 1
            )
            SELECT [year], [month], [quarter], use_chip, card_type, fraud_status,
                   transaction_id, amount, transaction_hour, errors, mcc_description
            FROM ranked WHERE rn <= 30
        """), "snap_audit_top")

        if needs("snap_customers_base"):
            print("[5/9] Exporting snap_customers_base...", flush=True)
            save_parquet(run_query(conn, """
            WITH act AS (
                SELECT customer_key,
                    COUNT(*) AS tx_count,
                    SUM(amount) AS total_spend,
                    AVG(CASE WHEN is_refund = 0 THEN amount END) AS avg_spend
                FROM gold.Fact_Transactions WITH (NOLOCK)
                GROUP BY customer_key
            )
            SELECT
                cu.customer_key, cu.client_id, cu.current_age, cu.age_group, cu.gender,
                cu.yearly_income, cu.per_capita_income, cu.total_debt, cu.credit_score,
                cu.num_credit_cards, cu.latitude, cu.longitude,
                ISNULL(a.tx_count, 0) AS tx_count,
                ISNULL(a.total_spend, 0) AS total_spend,
                ISNULL(a.avg_spend, 0) AS avg_spend
            FROM gold.Dim_Customer cu WITH (NOLOCK)
            LEFT JOIN act a ON cu.customer_key = a.customer_key
        """), "snap_customers_base")

        if needs("snap_customer_activity"):
            print("[5b/9] Exporting snap_customer_activity...", flush=True)
            save_parquet(run_query(conn, """
            SELECT
                f.customer_key, d.[year], d.[quarter], f.use_chip, c.card_type, f.fraud_status,
                COUNT(*) AS tx_count,
                SUM(f.amount) AS total_spend,
                SUM(CASE WHEN f.is_refund = 0 THEN f.amount ELSE 0 END) AS purchase_sum,
                SUM(CASE WHEN f.is_refund = 0 THEN 1 ELSE 0 END) AS purchase_count
            FROM gold.Fact_Transactions f WITH (NOLOCK)
            JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
            JOIN gold.Dim_Card c WITH (NOLOCK) ON f.card_key = c.card_key
            GROUP BY f.customer_key, d.[year], d.[quarter], f.use_chip, c.card_type, f.fraud_status
        """), "snap_customer_activity")

        if needs("snap_age_channel"):
            print("[6/9] Exporting snap_age_channel...", flush=True)
            save_parquet(run_query(conn, """
            SELECT
                d.[year], d.[quarter], c.card_type, f.fraud_status,
                cu.age_group, f.use_chip, COUNT(*) AS tx_count
            FROM gold.Fact_Transactions f WITH (NOLOCK)
            JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
            JOIN gold.Dim_Card c WITH (NOLOCK) ON f.card_key = c.card_key
            JOIN gold.Dim_Customer cu WITH (NOLOCK) ON f.customer_key = cu.customer_key
            GROUP BY d.[year], d.[quarter], c.card_type, f.fraud_status, cu.age_group, f.use_chip
        """), "snap_age_channel")

        if needs("snap_cards_dim"):
            print("[7/9] Exporting snap_cards_dim...", flush=True)
            save_parquet(run_query(conn, """
            SELECT card_key, card_type, has_chip FROM gold.Dim_Card WITH (NOLOCK)
        """), "snap_cards_dim")

        if needs("snap_card_usage"):
            print("[7b/9] Exporting snap_card_usage...", flush=True)
            save_parquet(run_query(conn, """
            SELECT DISTINCT
                f.card_key, d.[year], d.[quarter], f.use_chip, f.fraud_status
            FROM gold.Fact_Transactions f WITH (NOLOCK)
            JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
        """), "snap_card_usage")

        if needs("snap_geo_state"):
            print("[8/9] Exporting snap_geo_state...", flush=True)
            save_parquet(run_query(conn, """
            SELECT
                d.[year], d.[quarter], f.use_chip, c.card_type, f.fraud_status,
                l.merchant_state, CAST(l.is_online AS INT) AS is_online,
                COUNT(*) AS tx_count,
                SUM(f.amount) AS total_amt,
                SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_cases,
                SUM(CASE WHEN f.is_fraud IS NOT NULL THEN 1 ELSE 0 END) AS labeled_count
            FROM gold.Fact_Transactions f WITH (NOLOCK)
            JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
            JOIN gold.Dim_Card c WITH (NOLOCK) ON f.card_key = c.card_key
            JOIN gold.Dim_Location l WITH (NOLOCK) ON f.location_key = l.location_key
            GROUP BY d.[year], d.[quarter], f.use_chip, c.card_type, f.fraud_status, l.merchant_state, l.is_online
        """), "snap_geo_state")

        if needs("snap_geo_city"):
            print("[8b/9] Exporting snap_geo_city...", flush=True)
            df_cities = run_query(conn, """
                SELECT TOP 200 l.merchant_city, l.merchant_state
                FROM gold.Fact_Transactions f WITH (NOLOCK)
                JOIN gold.Dim_Location l WITH (NOLOCK) ON f.location_key = l.location_key
                WHERE l.is_online = 0 AND l.merchant_city IS NOT NULL AND l.merchant_city <> 'ONLINE'
                  AND LEN(l.merchant_state) = 2
                GROUP BY l.merchant_city, l.merchant_state
                ORDER BY SUM(f.amount) DESC
            """)
            top_locs = run_query(conn, """
                SELECT location_key, merchant_city, merchant_state
                FROM gold.Dim_Location WITH (NOLOCK)
                WHERE is_online = 0 AND merchant_city IS NOT NULL AND merchant_city <> 'ONLINE'
                  AND LEN(merchant_state) = 2
            """)
            top_locs = top_locs.merge(df_cities, on=["merchant_city", "merchant_state"], how="inner")
            loc_keys = ",".join(str(int(k)) for k in top_locs["location_key"].tolist())
            save_parquet(run_query(conn, f"""
                SELECT
                    d.[year], d.[quarter], f.use_chip, c.card_type, f.fraud_status,
                    l.merchant_city, l.merchant_state,
                    SUM(f.amount) AS total_amt
                FROM gold.Fact_Transactions f WITH (NOLOCK)
                JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
                JOIN gold.Dim_Card c WITH (NOLOCK) ON f.card_key = c.card_key
                JOIN gold.Dim_Location l WITH (NOLOCK) ON f.location_key = l.location_key
                WHERE f.location_key IN ({loc_keys})
                GROUP BY d.[year], d.[quarter], f.use_chip, c.card_type, f.fraud_status, l.merchant_city, l.merchant_state
            """), "snap_geo_city")

        print("[9/9] Exporting snap_dim_values.json...", flush=True)
        states = run_query(conn, "SELECT DISTINCT merchant_state FROM gold.Dim_Location WITH (NOLOCK) WHERE merchant_state IS NOT NULL ORDER BY merchant_state")["merchant_state"].astype(str).tolist()
        mccs = run_query(conn, "SELECT DISTINCT mcc_description FROM gold.Dim_Merchant WITH (NOLOCK) WHERE mcc_description IS NOT NULL ORDER BY mcc_description")["mcc_description"].astype(str).tolist()
        dim_path = CACHE_DIR / "snap_dim_values.json"
        dim_path.write_text(json.dumps({"merchant_state": states, "mcc_description": mccs}, indent=1), encoding="utf-8")
        print(f"  saved {dim_path.name:<32} ({dim_path.stat().st_size / 1024:>7.1f} KB)", flush=True)

    total_kb = sum(p.stat().st_size for p in CACHE_DIR.iterdir()) / 1024
    print(f"\nDone! Total cache size: {total_kb / 1024:.2f} MB across {len(list(CACHE_DIR.iterdir()))} files.")


if __name__ == "__main__":
    main()

"""
===============================================================================
Financial Transaction Intelligence Platform
Full End-to-End Python ETL Pipeline (Bronze -> Silver -> Gold Star Schema)
Target Database: Microsoft SQL Server (FinancialDW.gold)
===============================================================================
Description:
    Extracts raw Kaggle CSV and JSON datasets (13.3M+ transactions),
    applies standardized data cleaning and business transformations in memory-safe
    chunks, derives analytical flags, resolves Surrogate Keys, and loads the
    conformed Star Schema (5 Dimensions + 1 Fact Table) into SQL Server.
===============================================================================
"""

import json
import os
import pandas as pd
import pyodbc
from sqlalchemy import create_engine, text

# ---------------------------------------------------------------------------
# 1. Configuration & Database Connection
# ---------------------------------------------------------------------------
DATA_DIR = os.environ.get("BIDM_DATA_DIR", r"C:\Users\abdul\Desktop\Financial_Transaction_data")
SERVER = os.environ.get("BIDM_SQL_SERVER", r".\SQLEXPRESS")
DATABASE = "FinancialDW"

CONN_STR = (
    f"mssql+pyodbc://@{SERVER}/{DATABASE}"
    "?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes"
)

# fast_executemany=True enables high-speed batch inserts into SQL Server
engine = create_engine(CONN_STR, fast_executemany=True)


# ---------------------------------------------------------------------------
# 2. Reusable Transformation Helpers (Silver Rules)
# ---------------------------------------------------------------------------
def clean_currency(series: pd.Series) -> pd.Series:
    """Strip '$' and commas from currency strings and cast to float."""
    return (
        series.astype(str)
        .str.replace("$", "", regex=False)
        .str.replace(",", "", regex=False)
        .astype(float)
    )


def assign_age_group(age: int) -> str:
    """Bin customer numeric age into standard demographic bands."""
    if age <= 25:
        return "18-25"
    elif age <= 35:
        return "26-35"
    elif age <= 50:
        return "36-50"
    elif age <= 65:
        return "51-65"
    return "65+"


def clean_location_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Standardize merchant location fields and derive is_online flag.
    Note: fillna() is applied BEFORE astype(str) to prevent Pandas from
    preserving NaN values as missing in newer StringDtype implementations.
    """
    city = (
        df["merchant_city"]
        .fillna("ONLINE")
        .astype(str)
        .str.strip()
        .replace({"": "ONLINE", "nan": "ONLINE", "None": "ONLINE"})
        .fillna("ONLINE")
        .str.slice(0, 100)
    )
    state = (
        df["merchant_state"]
        .fillna("ONLINE")
        .astype(str)
        .str.strip()
        .replace({"": "ONLINE", "nan": "ONLINE", "None": "ONLINE"})
        .fillna("ONLINE")
        .str.slice(0, 50)
    )
    zip_clean = (
        df["zip"]
        .fillna("N/A")
        .astype(str)
        .str.replace(r"\.0$", "", regex=True)
        .str.strip()
        .replace({"nan": "N/A", "None": "N/A", "": "N/A", "<NA>": "N/A"})
        .fillna("N/A")
        .str.slice(0, 20)
    )
    is_online = ((df["use_chip"] == "Online Transaction") | (state == "ONLINE")).astype(int)

    return pd.DataFrame({
        "merchant_city": city,
        "merchant_state": state,
        "zip": zip_clean,
        "is_online": is_online,
    })


# ---------------------------------------------------------------------------
# 3. Stage A: Load Static Dimensions (Dim_Customer, Dim_Card, Dim_Date)
# ---------------------------------------------------------------------------
def load_static_dimensions() -> None:
    """Extract, clean, and load Customer, Card, and Date dimensions."""
    # 3A. gold.Dim_Customer (2,000 rows)
    print("[1/5] Loading gold.Dim_Customer...")
    users = pd.read_csv(os.path.join(DATA_DIR, "users_data.csv"))
    dim_customer = pd.DataFrame({
        "client_id": users["id"],
        "current_age": users["current_age"],
        "age_group": users["current_age"].apply(assign_age_group),
        "gender": users["gender"],
        "yearly_income": clean_currency(users["yearly_income"]),
        "per_capita_income": clean_currency(users["per_capita_income"]),
        "total_debt": clean_currency(users["total_debt"]),
        "credit_score": users["credit_score"],
        "num_credit_cards": users["num_credit_cards"],
        "latitude": users["latitude"],
        "longitude": users["longitude"],
    })
    dim_customer.to_sql("Dim_Customer", engine, schema="gold", if_exists="append", index=False)
    print(f"      -> Loaded {len(dim_customer):,} customers.")

    # 3B. gold.Dim_Card (6,146 rows; excludes PII card_number/cvv & constant card_on_dark_web)
    print("[2/5] Loading gold.Dim_Card...")
    cards = pd.read_csv(os.path.join(DATA_DIR, "cards_data.csv"))
    dim_card = pd.DataFrame({
        "card_id": cards["id"],
        "card_brand": cards["card_brand"],
        "card_type": cards["card_type"],
        "has_chip": cards["has_chip"].map({"YES": 1, "NO": 0}),
        "credit_limit": clean_currency(cards["credit_limit"]),
        "acct_open_date": pd.to_datetime(cards["acct_open_date"], format="%m/%Y").dt.date,
        "expires": pd.to_datetime(cards["expires"], format="%m/%Y").dt.date,
    })
    dim_card.to_sql("Dim_Card", engine, schema="gold", if_exists="append", index=False)
    print(f"      -> Loaded {len(dim_card):,} cards.")

    # 3C. gold.Dim_Date (Programmatically generated calendar: 2010-01-01 to 2019-10-31)
    print("[3/5] Generating & loading gold.Dim_Date...")
    dates = pd.date_range(start="2010-01-01", end="2019-10-31", freq="D")
    dim_date = pd.DataFrame({
        "date_key": dates.strftime("%Y%m%d").astype(int),
        "full_date": dates.date,
        "day": dates.day,
        "month": dates.month,
        "month_name": dates.strftime("%B"),
        "quarter": dates.quarter,
        "year": dates.year,
        "day_of_week": dates.strftime("%A"),
        "is_weekend": dates.dayofweek.isin([5, 6]).astype(int),
    })
    dim_date.to_sql("Dim_Date", engine, schema="gold", if_exists="append", index=False)
    print(f"      -> Loaded {len(dim_date):,} calendar days.")


# ---------------------------------------------------------------------------
# 4. Stage B: Load High-Cardinality Dimensions (Dim_Merchant, Dim_Location)
# ---------------------------------------------------------------------------
def load_merchant_and_location_dimensions() -> None:
    """Scan transactions_data.csv in chunks to build Dim_Merchant and Dim_Location."""
    print("[4/5] Scanning transactions_data.csv for unique Merchants & Locations...")
    with open(os.path.join(DATA_DIR, "mcc_codes.json"), "r") as f:
        mcc_map = {int(k): v for k, v in json.load(f).items()}

    tx_path = os.path.join(DATA_DIR, "transactions_data.csv")
    use_cols = ["merchant_id", "mcc", "merchant_city", "merchant_state", "zip", "use_chip"]
    merchant_set = set()
    location_set = set()

    for i, chunk in enumerate(pd.read_csv(tx_path, usecols=use_cols, chunksize=1_000_000, low_memory=False)):
        m_pairs = chunk[["merchant_id", "mcc"]].drop_duplicates()
        merchant_set.update(zip(m_pairs["merchant_id"].astype(int), m_pairs["mcc"].astype(int)))

        loc_df = clean_location_columns(chunk).drop_duplicates()
        location_set.update(loc_df.itertuples(index=False, name=None))
        print(f"      Scanned chunk {i+1:02d}...")

    # Load gold.Dim_Merchant
    dim_merchant = pd.DataFrame(list(merchant_set), columns=["merchant_id", "mcc"])
    dim_merchant["mcc_description"] = dim_merchant["mcc"].map(mcc_map).fillna("Unknown")
    dim_merchant.to_sql("Dim_Merchant", engine, schema="gold", if_exists="append", index=False, chunksize=10_000)
    print(f"      -> Loaded {len(dim_merchant):,} unique merchants.")

    # Load gold.Dim_Location
    dim_location = pd.DataFrame(
        list(location_set), columns=["merchant_city", "merchant_state", "zip", "is_online"]
    )
    dim_location.to_sql("Dim_Location", engine, schema="gold", if_exists="append", index=False, chunksize=10_000)
    print(f"      -> Loaded {len(dim_location):,} unique locations.")


# ---------------------------------------------------------------------------
# 5. Stage C: Load Central Fact Table (Fact_Transactions - 13.3M Rows)
# ---------------------------------------------------------------------------
def load_fact_transactions() -> None:
    """Stream transactions, resolve Surrogate Keys, join fraud labels, and load."""
    print("[5/5] Loading Surrogate Key lookups from gold dimensions...")
    with engine.connect() as conn:
        cust_df = pd.read_sql("SELECT client_id, customer_key FROM gold.Dim_Customer", conn)
        cust_map = dict(zip(cust_df["client_id"], cust_df["customer_key"]))

        card_df = pd.read_sql("SELECT card_id, card_key FROM gold.Dim_Card", conn)
        card_map = dict(zip(card_df["card_id"], card_df["card_key"]))

        merch_df = pd.read_sql("SELECT merchant_id, mcc, merchant_key FROM gold.Dim_Merchant", conn)
        merch_map = dict(zip(zip(merch_df["merchant_id"], merch_df["mcc"]), merch_df["merchant_key"]))

        loc_df = pd.read_sql(
            "SELECT merchant_city, merchant_state, zip, is_online, location_key FROM gold.Dim_Location",
            conn,
        )
        loc_map = dict(
            zip(
                zip(loc_df["merchant_city"], loc_df["merchant_state"], loc_df["zip"], loc_df["is_online"].astype(int)),
                loc_df["location_key"],
            )
        )

    # Load fraud classification target into O(1) lookup sets
    print("      Loading train_fraud_labels.json...")
    with open(os.path.join(DATA_DIR, "train_fraud_labels.json"), "r") as f:
        fraud_raw = json.load(f)["target"]

    fraud_yes = {int(k) for k, v in fraud_raw.items() if v == "Yes"}
    fraud_no = {int(k) for k, v in fraud_raw.items() if v == "No"}
    del fraud_raw

    # Stream transactions in 500k chunks to keep memory footprint stable
    tx_path = os.path.join(DATA_DIR, "transactions_data.csv")
    total_loaded = 0

    for i, chunk in enumerate(pd.read_csv(tx_path, chunksize=500_000, low_memory=False)):
        dt = pd.to_datetime(chunk["date"])
        date_key = dt.dt.strftime("%Y%m%d").astype(int)
        tx_hour = dt.dt.hour.astype(int)

        amount = clean_currency(chunk["amount"])
        is_refund = (amount < 0).astype(int)

        loc_clean = clean_location_columns(chunk)

        customer_key = chunk["client_id"].astype(int).map(cust_map)
        card_key = chunk["card_id"].astype(int).map(card_map)
        merchant_key = [
            merch_map[(m, c)] for m, c in zip(chunk["merchant_id"].astype(int), chunk["mcc"].astype(int))
        ]
        location_key = [
            loc_map[(ct, st, zp, onl)]
            for ct, st, zp, onl in zip(
                loc_clean["merchant_city"],
                loc_clean["merchant_state"],
                loc_clean["zip"],
                loc_clean["is_online"],
            )
        ]

        # Preserve 3-state fraud visibility: 1 (Fraud), 0 (Legit), NULL (Unlabeled)
        tx_ids = chunk["id"].astype(int)
        is_yes = tx_ids.isin(fraud_yes)
        is_no = tx_ids.isin(fraud_no)

        is_fraud = pd.Series(pd.NA, index=chunk.index, dtype="Int64")
        is_fraud[is_yes] = 1
        is_fraud[is_no] = 0

        fraud_status = pd.Series("Unlabeled", index=chunk.index)
        fraud_status[is_yes] = "Fraud"
        fraud_status[is_no] = "Legit"

        fact_df = pd.DataFrame({
            "transaction_id": tx_ids,
            "customer_key": customer_key,
            "card_key": card_key,
            "merchant_key": merchant_key,
            "location_key": location_key,
            "date_key": date_key,
            "amount": amount,
            "transaction_hour": tx_hour,
            "use_chip": chunk["use_chip"].astype(str),
            "errors": chunk["errors"].fillna("No Error").astype(str),
            "is_refund": is_refund,
            "is_fraud": is_fraud,
            "fraud_status": fraud_status,
        })

        fact_df.to_sql("Fact_Transactions", engine, schema="gold", if_exists="append", index=False, chunksize=50_000)
        total_loaded += len(fact_df)
        print(f"      Chunk {i+1:02d} loaded -> Total rows in Fact_Transactions: {total_loaded:,}")


# ---------------------------------------------------------------------------
# 6. Stage D: Post-Load Verification Checks
# ---------------------------------------------------------------------------
def verify_warehouse() -> None:
    """Validate row counts, fraud coverage, and storage footprint in SQL Server."""
    print("\nRunning Post-Load Verification Checks...")
    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;"
    )
    cur = conn.cursor()

    for tbl in ["Dim_Customer", "Dim_Card", "Dim_Date", "Dim_Merchant", "Dim_Location", "Fact_Transactions"]:
        cur.execute(f"SELECT COUNT(*) FROM gold.{tbl}")
        print(f"  gold.{tbl:<18}: {cur.fetchone()[0]:>12,} rows")

    cur.execute("SELECT fraud_status, COUNT(*) FROM gold.Fact_Transactions GROUP BY fraud_status")
    print("  Fraud Breakdown:", cur.fetchall())

    cur.execute("SELECT SUM(size) * 8.0 / 1024 FROM sys.database_files")
    print(f"  Database Size: {cur.fetchone()[0]:,.1f} MB")
    conn.close()


if __name__ == "__main__":
    print("=== Starting Full FinancialDW ETL Pipeline ===")
    load_static_dimensions()
    load_merchant_and_location_dimensions()
    load_fact_transactions()
    verify_warehouse()
    print("=== ETL Pipeline Completed Successfully! ===")

"""
===============================================================================
Starter Template for Stage 4 (EDA) & Stage 5 (Data Mining) Teams
Connects Python directly to FinancialDW.gold in Microsoft SQL Server.
===============================================================================
"""

import pandas as pd
from sqlalchemy import create_engine

SERVER = r".\SQLEXPRESS"
DATABASE = "FinancialDW"

CONN_STR = (
    f"mssql+pyodbc://@{SERVER}/{DATABASE}"
    "?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes"
)
engine = create_engine(CONN_STR)


def load_customer_analytics_mart() -> pd.DataFrame:
    """
    Pull aggregated customer-level behavioral metrics (1,219 active customers; 781 inactive customers have no transactions)
    directly from SQL Server for Customer EDA & RFM/K-Means Clustering.
    """
    query = """
    SELECT
        c.customer_key,
        c.client_id,
        c.current_age,
        c.age_group,
        c.gender,
        c.yearly_income,
        c.total_debt,
        c.credit_score,
        c.num_credit_cards,
        COUNT(f.transaction_id)                                        AS total_tx,
        SUM(f.amount)                                                  AS net_spend,
        AVG(f.amount)                                                  AS avg_ticket,
        SUM(CASE WHEN f.is_refund = 1 THEN 1 ELSE 0 END)               AS refund_count,
        SUM(CASE WHEN l.is_online = 1 THEN 1 ELSE 0 END)               AS online_tx_count,
        SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END)                AS fraud_count,
        MAX(d.full_date)                                               AS last_tx_date
    FROM gold.Dim_Customer c
    JOIN gold.Fact_Transactions f ON c.customer_key = f.customer_key
    JOIN gold.Dim_Location l      ON f.location_key = l.location_key
    JOIN gold.Dim_Date d          ON f.date_key = d.date_key
    GROUP BY
        c.customer_key, c.client_id, c.current_age, c.age_group, c.gender,
        c.yearly_income, c.total_debt, c.credit_score, c.num_credit_cards;
    """
    return pd.read_sql(query, engine)


if __name__ == "__main__":
    print("Testing connection to FinancialDW & loading Customer Analytics Mart...")
    df_customers = load_customer_analytics_mart()
    print(f"Loaded {len(df_customers):,} customers with {df_customers.shape[1]} features!")
    print(df_customers.head())

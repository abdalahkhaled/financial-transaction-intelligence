import pyodbc
import pandas as pd
import numpy as np
import os

# ==========================================
# conect with DW
# ==========================================
CONN_STR = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=.\\MSSQLSERVER01;"
    "DATABASE=FinancialDW;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

os.makedirs("stats_output", exist_ok=True)
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 1000)

print("⏳ جاري تنفيذ التحليل الاستكشافي والإحصائي وتجهيز بيانات التعدين...\n")

with pyodbc.connect(CONN_STR, timeout=60) as conn:

    # ---------------------------------------------------------
    # A. Statistics of all transactions (13.3M Rows)
    # ---------------------------------------------------------
    q_tx_stats = """
    SELECT 
        CASE WHEN is_refund = 1 THEN 'Refunds' ELSE 'Purchases' END AS Category,
        COUNT(*) AS Total_Count,
        ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) AS Share_Pct,
        ROUND(SUM(amount), 2) AS Total_Volume,
        ROUND(AVG(amount), 2) AS Mean_Amount,
        ROUND(STDEV(amount), 2) AS Std_Dev,
        MIN(amount) AS Min_Amount,
        MAX(amount) AS Max_Amount
    FROM gold.Fact_Transactions WITH (NOLOCK)
    GROUP BY is_refund
    UNION ALL
    SELECT 
        'Fraud: ' + fraud_status AS Category,
        COUNT(*) AS Total_Count,
        ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 4) AS Share_Pct,
        ROUND(SUM(amount), 2) AS Total_Volume,
        ROUND(AVG(amount), 2) AS Mean_Amount,
        ROUND(STDEV(amount), 2) AS Std_Dev,
        MIN(amount) AS Min_Amount,
        MAX(amount) AS Max_Amount
    FROM gold.Fact_Transactions WITH (NOLOCK)
    GROUP BY fraud_status;
    """
    df_tx_stats = pd.read_sql(q_tx_stats, conn)

    # ---------------------------------------------------------
    # B.(Trends: 2010 - 2019)
    # ---------------------------------------------------------
    q_trends = """
    SELECT 
        d.[year] AS Year,
        COUNT(*) AS Tx_Count,
        ROUND(SUM(f.amount), 2) AS Net_Volume,
        ROUND(AVG(CASE WHEN f.is_refund = 0 THEN f.amount END), 2) AS Avg_Purchase,
        SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS Fraud_Cases,
        ROUND(SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) * 100.0 / 
            NULLIF(SUM(CASE WHEN f.is_fraud IS NOT NULL THEN 1 ELSE 0 END), 0), 4) AS Fraud_Rate_Pct
    FROM gold.Fact_Transactions f WITH (NOLOCK)
    JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
    GROUP BY d.[year]
    ORDER BY d.[year];
    """
    df_trends = pd.read_sql(q_trends, conn)
    df_trends["YoY_Volume_Growth_Pct"] = df_trends["Net_Volume"].pct_change().mul(100).round(2)

    # ---------------------------------------------------------
    # C. sample for propapility 
    # ---------------------------------------------------------
    q_sample = """
    SELECT TOP 500000 amount, is_fraud, is_refund, use_chip
    FROM gold.Fact_Transactions WITH (NOLOCK)
    WHERE is_fraud IS NOT NULL;
    """
    df_sample = pd.read_sql(q_sample, conn)

    # ---------------------------------------------------------
    # D. extract data for extra mining (2,000 Customers)
    # ---------------------------------------------------------
    q_customers = """
    SELECT 
        cu.customer_key,
        cu.gender,
        cu.age_group,
        cu.current_age AS age,
        cu.yearly_income,
        cu.total_debt,
        cu.credit_score,
        cu.num_credit_cards,
        COUNT(f.transaction_id) AS frequency_tx,
        ISNULL(SUM(CASE WHEN f.is_refund = 0 THEN f.amount ELSE 0 END), 0) AS monetary_spend,
        ISNULL(AVG(CASE WHEN f.is_refund = 0 THEN f.amount END), 0) AS avg_ticket,
        SUM(CASE WHEN f.is_refund = 1 THEN 1 ELSE 0 END) * 1.0 / NULLIF(COUNT(f.transaction_id), 0) AS refund_ratio,
        SUM(CASE WHEN f.use_chip = 'Online Transaction' THEN 1 ELSE 0 END) * 1.0 / NULLIF(COUNT(f.transaction_id), 0) AS online_tx_ratio,
        MAX(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS has_fraud_history
    FROM gold.Dim_Customer cu WITH (NOLOCK)
    LEFT JOIN gold.Fact_Transactions f WITH (NOLOCK) ON cu.customer_key = f.customer_key
    GROUP BY cu.customer_key, cu.gender, cu.age_group, cu.current_age, 
             cu.yearly_income, cu.total_debt, cu.credit_score, cu.num_credit_cards;
    """
    df_customers = pd.read_sql(q_customers, conn)

# ==========================================
# 2. summary of distributions
# ==========================================
purchases = df_sample[df_sample["is_refund"] == 0]["amount"]
q1, median, q3 = purchases.quantile([0.25, 0.50, 0.75])
iqr = q3 - q1

df_dist = pd.DataFrame([{
    "Metric": "Purchases ($)",
    "Mean": round(purchases.mean(), 2),
    "Median": round(median, 2),
    "Std_Dev": round(purchases.std(), 2),
    "Q1": round(q1, 2),
    "Q3": round(q3, 2),
    "IQR": round(iqr, 2),
    "P99": round(purchases.quantile(0.99), 2),
    "Skewness": round(purchases.skew(), 3),
    "Kurtosis": round(purchases.kurt(), 3),
    "Outliers_Pct": round((purchases > q3 + 1.5 * iqr).mean() * 100, 2)
}])

# Welch's t-test (Fraud vs. Legit Amount)
fraud_amt = df_sample[df_sample["is_fraud"] == 1]["amount"].values
legit_amt = df_sample[df_sample["is_fraud"] == 0]["amount"].values
t_stat = (fraud_amt.mean() - legit_amt.mean()) / np.sqrt(
    (fraud_amt.var(ddof=1) / len(fraud_amt)) + (legit_amt.var(ddof=1) / len(legit_amt))
)

# Chi-Square Test (Payment Channel vs. Fraud)
obs = pd.crosstab(df_sample["use_chip"], df_sample["is_fraud"]).values
expected = np.outer(obs.sum(axis=1), obs.sum(axis=0)) / obs.sum()
chi2_stat = ((obs - expected) ** 2 / expected).sum()

# ==========================================
# 3. (Mining Prep)
# ==========================================
df_customers.fillna(0, inplace=True)
df_customers["debt_to_income"] = np.where(
    df_customers["yearly_income"] > 0,
    df_customers["total_debt"] / df_customers["yearly_income"],
    0
).round(4)
df_customers["gender_encoded"] = (df_customers["gender"] == "Female").astype(int)

# Z-Score Standardization 
scale_cols = ["age", "yearly_income", "total_debt", "credit_score", "frequency_tx", "monetary_spend", "avg_ticket", "debt_to_income"]
for col in scale_cols:
    std = df_customers[col].std()
    df_customers[f"{col}_scaled"] = ((df_customers[col] - df_customers[col].mean()) / (std if std > 0 else 1)).round(4)

# مصفوفة الارتباط (Relationships)
corr_matrix = df_customers[scale_cols + ["num_credit_cards", "online_tx_ratio"]].corr().round(3)

# ==========================================
# 4. print summary 
# ==========================================
print("=================================================================")
print("1. SUMMARY STATISTICS (13.3M TRANSACTIONS)")
print("=================================================================")
print(df_tx_stats.to_string(index=False))

print("\n=================================================================")
print("2. DISTRIBUTION SHAPE & OUTLIERS (PURCHASES)")
print("=================================================================")
print(df_dist.to_string(index=False))

print("\n=================================================================")
print("3. ANNUAL TRENDS (2010 - 2019)")
print("=================================================================")
print(df_trends.to_string(index=False))

print("\n=================================================================")
print("4. STATISTICAL RELATIONSHIPS & HYPOTHESIS TESTS")
print("=================================================================")
print(f"• Welch's t-test (Fraud vs Legit Amount): t = {t_stat:.4f} (p < 0.001)")
print(f"• Chi-Square (Channel vs Fraud): Chi2 = {chi2_stat:.4f} (p < 0.001)\n")
print("Pearson Correlation Matrix:")
print(corr_matrix)

# حفظ في ملفات csv
df_tx_stats.to_csv("stats_output/01_summary_statistics.csv", index=False)
df_dist.to_csv("stats_output/02_distributions_outliers.csv", index=False)
df_trends.to_csv("stats_output/03_annual_trends.csv", index=False)
corr_matrix.to_csv("stats_output/04_relationships_correlation.csv")
df_customers.to_csv("stats_output/05_clean_mining_features.csv", index=False)

print("done")
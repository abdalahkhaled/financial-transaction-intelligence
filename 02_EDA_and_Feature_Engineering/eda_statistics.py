"""
Stage 4: Exploratory Data Analysis (EDA), Statistical Hypothesis Testing,
Feature Engineering & Visualization for FinancialDW.gold (13.3M Transactions).

Note: Named `eda_statistics.py` (not `statistics.py`) to avoid shadowing
Python's built-in `statistics` module required by Seaborn/SciPy.

Usage:
    python eda_statistics.py

Environment Variables:
    BIDM_SQL_SERVER  (optional, default: .\\SQLEXPRESS)
"""

import os
import urllib.parse
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from sqlalchemy import create_engine

# ==============================================================================
# 1. Database Connection & Output Setup
# ==============================================================================
SERVER = os.environ.get("BIDM_SQL_SERVER", r".\SQLEXPRESS")
DATABASE = "FinancialDW"

odbc_params = urllib.parse.quote_plus(
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    f"Trusted_Connection=yes;"
    f"TrustServerCertificate=yes;"
)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={odbc_params}")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATS_DIR = os.path.join(BASE_DIR, "stats_output")
CHARTS_DIR = os.path.join(BASE_DIR, "charts")
os.makedirs(STATS_DIR, exist_ok=True)
os.makedirs(CHARTS_DIR, exist_ok=True)

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 1000)
sns.set_theme(style="whitegrid", palette="deep")

print(f"Connecting to SQL Server ({SERVER} / {DATABASE})...", flush=True)

with engine.connect() as conn:
    # --------------------------------------------------------------------------
    # A. Full Warehouse Summary Statistics (13,305,915 Rows)
    # --------------------------------------------------------------------------
    print("[1/7] Running warehouse summary statistics (13.3M rows)...", flush=True)
    q_tx_stats = """
    SELECT
        CASE WHEN is_refund = 1 THEN 'Refunds' ELSE 'Purchases' END AS Category,
        COUNT_BIG(*) AS Total_Count,
        ROUND(COUNT_BIG(*) * 100.0 / SUM(COUNT_BIG(*)) OVER(), 2) AS Share_Pct,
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
        COUNT_BIG(*) AS Total_Count,
        ROUND(COUNT_BIG(*) * 100.0 / SUM(COUNT_BIG(*)) OVER(), 4) AS Share_Pct,
        ROUND(SUM(amount), 2) AS Total_Volume,
        ROUND(AVG(amount), 2) AS Mean_Amount,
        ROUND(STDEV(amount), 2) AS Std_Dev,
        MIN(amount) AS Min_Amount,
        MAX(amount) AS Max_Amount
    FROM gold.Fact_Transactions WITH (NOLOCK)
    GROUP BY fraud_status;
    """
    df_tx_stats = pd.read_sql(q_tx_stats, conn)

    # --------------------------------------------------------------------------
    # B. Annual Trends & Weekend Effect (Combined single Fact+Dim_Date scan)
    # --------------------------------------------------------------------------
    print("[2/7] Running annual trends & weekend fraud breakdown...", flush=True)
    q_date_agg = """
    SELECT
        d.[year] AS Year,
        d.is_weekend,
        COUNT_BIG(*) AS Tx_Count,
        ROUND(SUM(f.amount), 2) AS Net_Volume,
        SUM(CASE WHEN f.is_refund = 0 THEN f.amount ELSE 0 END) AS Purchase_Volume,
        SUM(CASE WHEN f.is_refund = 0 THEN 1 ELSE 0 END) AS Purchase_Count,
        SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS Fraud_Cases,
        SUM(CASE WHEN f.is_fraud IS NOT NULL THEN 1 ELSE 0 END) AS Labeled_Tx
    FROM gold.Fact_Transactions f WITH (NOLOCK)
    JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
    GROUP BY d.[year], d.is_weekend;
    """
    df_date_agg = pd.read_sql(q_date_agg, conn)

    df_trends = (
        df_date_agg.groupby("Year", as_index=False)
        .agg(
            Tx_Count=("Tx_Count", "sum"),
            Net_Volume=("Net_Volume", "sum"),
            Purchase_Volume=("Purchase_Volume", "sum"),
            Purchase_Count=("Purchase_Count", "sum"),
            Fraud_Cases=("Fraud_Cases", "sum"),
            Labeled_Tx=("Labeled_Tx", "sum"),
        )
        .sort_values("Year")
    )
    df_trends["Avg_Purchase"] = (df_trends["Purchase_Volume"] / df_trends["Purchase_Count"]).round(2)
    df_trends["Fraud_Rate_Pct"] = (df_trends["Fraud_Cases"] * 100.0 / df_trends["Labeled_Tx"]).round(4)
    df_trends["YoY_Volume_Growth_Pct"] = df_trends["Net_Volume"].pct_change().mul(100).round(2)
    df_trends = df_trends[["Year", "Tx_Count", "Net_Volume", "Avg_Purchase", "Fraud_Cases", "Labeled_Tx", "Fraud_Rate_Pct", "YoY_Volume_Growth_Pct"]]

    df_weekend = (
        df_date_agg.groupby("is_weekend", as_index=False)
        .agg(labeled_tx=("Labeled_Tx", "sum"), fraud_cases=("Fraud_Cases", "sum"))
    )
    df_weekend["day_type"] = np.where(df_weekend["is_weekend"].astype(bool), "Weekend", "Weekday")
    df_weekend["fraud_rate_pct"] = (df_weekend["fraud_cases"] * 100.0 / df_weekend["labeled_tx"]).round(4)
    df_weekend = df_weekend[["day_type", "labeled_tx", "fraud_cases", "fraud_rate_pct"]]

    # --------------------------------------------------------------------------
    # C. Deterministic Unbiased ~4% Sample Across All Years for Distribution Shape
    # --------------------------------------------------------------------------
    print("[3/7] Pulling unbiased distribution sample (~350k rows + all fraud)...", flush=True)
    q_sample = """
    SELECT amount, is_fraud, is_refund
    FROM gold.Fact_Transactions WITH (NOLOCK)
    WHERE is_fraud IS NOT NULL
      AND (ABS(CHECKSUM(transaction_id)) % 25 = 0 OR is_fraud = 1);
    """
    df_sample = pd.read_sql(q_sample, conn)

    # --------------------------------------------------------------------------
    # D. Exact Population Aggregates for Welch's t-test, Channel Chi2 & Hourly Fraud
    # --------------------------------------------------------------------------
    print("[4/7] Computing exact hypothesis tests & hourly fraud rates (8.91M labeled)...", flush=True)
    q_welch = """
    SELECT
        is_fraud,
        COUNT_BIG(*) AS n,
        AVG(CAST(amount AS FLOAT)) AS mean_amt,
        STDEV(CAST(amount AS FLOAT)) AS std_amt
    FROM gold.Fact_Transactions WITH (NOLOCK)
    WHERE is_fraud IS NOT NULL
    GROUP BY is_fraud;
    """
    df_welch = pd.read_sql(q_welch, conn).set_index("is_fraud")

    q_chi2 = """
    SELECT
        use_chip,
        SUM(CASE WHEN is_fraud = 0 THEN 1 ELSE 0 END) AS legit_count,
        SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
        COUNT_BIG(*) AS total_labeled,
        ROUND(SUM(CASE WHEN is_fraud = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT_BIG(*), 4) AS fraud_rate_pct
    FROM gold.Fact_Transactions WITH (NOLOCK)
    WHERE is_fraud IS NOT NULL
    GROUP BY use_chip
    ORDER BY fraud_rate_pct DESC;
    """
    df_channel = pd.read_sql(q_chi2, conn)

    q_hourly = """
    SELECT
        f.transaction_hour,
        COUNT_BIG(*) AS labeled_tx,
        SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_cases,
        ROUND(SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT_BIG(*), 4) AS fraud_rate_pct
    FROM gold.Fact_Transactions f WITH (NOLOCK)
    WHERE f.is_fraud IS NOT NULL
    GROUP BY f.transaction_hour
    ORDER BY f.transaction_hour;
    """
    df_hourly = pd.read_sql(q_hourly, conn)

    # --------------------------------------------------------------------------
    # E. High-Risk Geography & Merchant Categories (Groups >= 1,000 Labeled Tx)
    # --------------------------------------------------------------------------
    print("[5/7] Aggregating high-risk states & MCC categories...", flush=True)
    q_states = """
    SELECT TOP 15
        loc.merchant_state,
        COUNT_BIG(*) AS labeled_tx,
        SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_cases,
        ROUND(SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT_BIG(*), 4) AS fraud_rate_pct
    FROM gold.Fact_Transactions f WITH (NOLOCK)
    JOIN gold.Dim_Location loc WITH (NOLOCK) ON f.location_key = loc.location_key
    WHERE f.is_fraud IS NOT NULL
    GROUP BY loc.merchant_state
    HAVING COUNT_BIG(*) >= 1000
    ORDER BY fraud_rate_pct DESC;
    """
    df_states = pd.read_sql(q_states, conn)

    q_mcc = """
    SELECT TOP 15
        m.mcc,
        m.mcc_description,
        COUNT_BIG(*) AS labeled_tx,
        SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_cases,
        ROUND(SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT_BIG(*), 4) AS fraud_rate_pct
    FROM gold.Fact_Transactions f WITH (NOLOCK)
    JOIN gold.Dim_Merchant m WITH (NOLOCK) ON f.merchant_key = m.merchant_key
    WHERE f.is_fraud IS NOT NULL
    GROUP BY m.mcc, m.mcc_description
    HAVING COUNT_BIG(*) >= 1000
    ORDER BY fraud_rate_pct DESC;
    """
    df_mcc = pd.read_sql(q_mcc, conn)

    # --------------------------------------------------------------------------
    # F. Customer Feature Mart (2,000 Dim_Customer: 1,219 Active + 781 Inactive)
    # --------------------------------------------------------------------------
    print("[6/7] Building Customer Feature Mart (2,000 profiles)...", flush=True)
    q_customers = """
    WITH cust_tx AS (
        SELECT
            f.customer_key,
            COUNT_BIG(*) AS frequency_tx,
            SUM(CASE WHEN f.is_refund = 0 THEN f.amount ELSE 0 END) AS monetary_spend,
            AVG(CASE WHEN f.is_refund = 0 THEN f.amount END) AS avg_ticket,
            SUM(CASE WHEN f.is_refund = 1 THEN 1 ELSE 0 END) * 1.0 / COUNT_BIG(*) AS refund_ratio,
            SUM(CASE WHEN f.use_chip = 'Online Transaction' THEN 1 ELSE 0 END) * 1.0 / COUNT_BIG(*) AS online_tx_ratio,
            SUM(CASE WHEN f.transaction_hour BETWEEN 0 AND 5 THEN 1 ELSE 0 END) * 1.0 / COUNT_BIG(*) AS night_tx_ratio,
            SUM(CASE WHEN f.errors <> 'No Error' THEN 1 ELSE 0 END) * 1.0 / COUNT_BIG(*) AS error_rate,
            MAX(f.date_key) AS max_date_key,
            MAX(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS has_fraud_history
        FROM gold.Fact_Transactions f WITH (NOLOCK)
        GROUP BY f.customer_key
    )
    SELECT
        cu.customer_key,
        cu.client_id,
        cu.gender,
        cu.age_group,
        cu.current_age AS age,
        cu.yearly_income,
        cu.total_debt,
        cu.credit_score,
        cu.num_credit_cards,
        ISNULL(ct.frequency_tx, 0) AS frequency_tx,
        ISNULL(ct.monetary_spend, 0) AS monetary_spend,
        ISNULL(ct.avg_ticket, 0) AS avg_ticket,
        ISNULL(ct.refund_ratio, 0) AS refund_ratio,
        ISNULL(ct.online_tx_ratio, 0) AS online_tx_ratio,
        ISNULL(ct.night_tx_ratio, 0) AS night_tx_ratio,
        ISNULL(ct.error_rate, 0) AS error_rate,
        ISNULL(DATEDIFF(DAY, d.full_date, DATEFROMPARTS(2019, 10, 31)), -1) AS recency_days,
        ISNULL(ct.has_fraud_history, 0) AS has_fraud_history
    FROM gold.Dim_Customer cu WITH (NOLOCK)
    LEFT JOIN cust_tx ct ON cu.customer_key = ct.customer_key
    LEFT JOIN gold.Dim_Date d WITH (NOLOCK) ON ct.max_date_key = d.date_key;
    """
    df_customers = pd.read_sql(q_customers, conn)

# ==============================================================================
# 2. Distribution Shape & Exact Statistical Hypothesis Tests
# ==============================================================================
print("[7/7] Computing distributions, hypothesis tests, features & charts...", flush=True)

purchases_sample = df_sample[df_sample["is_refund"] == 0]["amount"]
q1, median, q3 = purchases_sample.quantile([0.25, 0.50, 0.75])
iqr = q3 - q1

df_dist = pd.DataFrame([{
    "Metric": "Purchases ($)",
    "Sample_N": len(purchases_sample),
    "Mean": round(purchases_sample.mean(), 2),
    "Median": round(median, 2),
    "Std_Dev": round(purchases_sample.std(), 2),
    "Q1": round(q1, 2),
    "Q3": round(q3, 2),
    "IQR": round(iqr, 2),
    "P95": round(purchases_sample.quantile(0.95), 2),
    "P99": round(purchases_sample.quantile(0.99), 2),
    "Skewness": round(purchases_sample.skew(), 3),
    "Kurtosis": round(purchases_sample.kurt(), 3),
    "Outliers_Pct": round((purchases_sample > q3 + 1.5 * iqr).mean() * 100, 2),
}])

t_stat, t_pval = stats.ttest_ind_from_stats(
    mean1=df_welch.loc[1, "mean_amt"],
    std1=df_welch.loc[1, "std_amt"],
    nobs1=df_welch.loc[1, "n"],
    mean2=df_welch.loc[0, "mean_amt"],
    std2=df_welch.loc[0, "std_amt"],
    nobs2=df_welch.loc[0, "n"],
    equal_var=False,
)

obs = df_channel[["legit_count", "fraud_count"]].values
chi2_stat, chi2_pval, chi2_dof, _ = stats.chi2_contingency(obs)
cramers_v = np.sqrt(chi2_stat / (obs.sum() * (min(obs.shape) - 1)))

df_tests = pd.DataFrame([
    {
        "Test": "Welch's t-test (Fraud vs Legit Amount)",
        "Statistic": round(float(t_stat), 4),
        "p_value": f"{t_pval:.4e}",
        "Effect_Size": f"Mean Fraud=${df_welch.loc[1, 'mean_amt']:.2f} vs Legit=${df_welch.loc[0, 'mean_amt']:.2f}",
    },
    {
        "Test": "Chi-Square (Payment Channel vs Fraud)",
        "Statistic": round(float(chi2_stat), 4),
        "p_value": f"{chi2_pval:.4e}",
        "Effect_Size": f"Cramer's V={cramers_v:.4f} (dof={chi2_dof})",
    },
])

# ==============================================================================
# 3. Feature Engineering & Customer Segmentation Prep
# ==============================================================================
df_customers["is_active"] = (df_customers["frequency_tx"] > 0).astype(int)
df_customers["debt_to_income"] = np.where(
    df_customers["yearly_income"] > 0,
    df_customers["total_debt"] / df_customers["yearly_income"],
    0.0,
).round(4)
df_customers["gender_encoded"] = (df_customers["gender"] == "Female").astype(int)

df_active = df_customers[df_customers["is_active"] == 1].copy()

scale_cols = [
    "age", "yearly_income", "total_debt", "credit_score",
    "frequency_tx", "monetary_spend", "avg_ticket", "debt_to_income",
]
for col in scale_cols:
    std = df_active[col].std()
    df_active[f"{col}_scaled"] = ((df_active[col] - df_active[col].mean()) / (std if std > 0 else 1)).round(4)

corr_cols = scale_cols + ["num_credit_cards", "online_tx_ratio", "night_tx_ratio", "refund_ratio"]
corr_matrix = df_active[corr_cols].corr().round(3)

# ==============================================================================
# 4. Save CSV Outputs
# ==============================================================================
df_tx_stats.to_csv(os.path.join(STATS_DIR, "01_summary_statistics.csv"), index=False)
df_dist.to_csv(os.path.join(STATS_DIR, "02_distributions_outliers.csv"), index=False)
df_trends.to_csv(os.path.join(STATS_DIR, "03_annual_trends.csv"), index=False)
corr_matrix.to_csv(os.path.join(STATS_DIR, "04_relationships_correlation.csv"))
df_hourly.to_csv(os.path.join(STATS_DIR, "05_hourly_fraud.csv"), index=False)
df_weekend.to_csv(os.path.join(STATS_DIR, "06_weekend_fraud.csv"), index=False)
df_channel.to_csv(os.path.join(STATS_DIR, "07_channel_fraud.csv"), index=False)
df_states.to_csv(os.path.join(STATS_DIR, "08_state_fraud_top15.csv"), index=False)
df_mcc.to_csv(os.path.join(STATS_DIR, "09_mcc_fraud_top15.csv"), index=False)
df_active.to_csv(os.path.join(STATS_DIR, "10_clean_mining_features_active.csv"), index=False)
df_customers.to_csv(os.path.join(STATS_DIR, "11_all_customers_profile.csv"), index=False)
df_tests.to_csv(os.path.join(STATS_DIR, "12_hypothesis_tests.csv"), index=False)

# ==============================================================================
# 5. Generate Publication-Quality EDA Charts
# ==============================================================================
fig, axes = plt.subplots(1, 2, figsize=(13, 5))
p_capped = purchases_sample[purchases_sample <= 300]
axes[0].hist(p_capped, bins=50, color="#2563EB", alpha=0.85, edgecolor="white")
axes[0].axvline(median, color="#DC2626", linestyle="--", linewidth=1.8, label=f"Median: ${median:.2f}")
axes[0].axvline(purchases_sample.mean(), color="#F59E0B", linestyle="-", linewidth=1.8, label=f"Mean: ${purchases_sample.mean():.2f}")
axes[0].set_title("Purchase Amount Distribution (Capped at $300)", fontsize=12, fontweight="bold")
axes[0].set_xlabel("Amount ($)")
axes[0].set_ylabel("Transaction Count (Sample)")
axes[0].legend()

bp_data = df_sample[(df_sample["amount"] > 0) & (df_sample["amount"] <= 500)].copy()
bp_data["Class"] = bp_data["is_fraud"].map({0: "Legit", 1: "Fraud"})
sns.boxplot(data=bp_data, x="Class", y="amount", hue="Class", palette={"Legit": "#3B82F6", "Fraud": "#EF4444"}, legend=False, ax=axes[1])
axes[1].set_title("Purchase Amount: Legit vs Fraud (<= $500)", fontsize=12, fontweight="bold")
axes[1].set_xlabel("")
axes[1].set_ylabel("Amount ($)")
plt.tight_layout()
plt.savefig(os.path.join(CHARTS_DIR, "01_amount_distribution_and_outliers.png"), dpi=160)
plt.close()

fig, axes = plt.subplots(1, 2, figsize=(13, 5))
axes[0].bar(df_trends["Year"].astype(str), df_trends["Net_Volume"] / 1e6, color="#1D4ED8", alpha=0.88)
axes[0].set_title("Annual Net Transaction Volume ($M) [2019 = Jan-Oct]", fontsize=11, fontweight="bold")
axes[0].set_ylabel("Net Volume ($ Millions)")
axes[0].tick_params(axis="x", rotation=45)

axes[1].plot(df_trends["Year"].astype(str), df_trends["Fraud_Rate_Pct"], marker="o", color="#DC2626", linewidth=2.4)
axes[1].fill_between(df_trends["Year"].astype(str), df_trends["Fraud_Rate_Pct"], color="#FCA5A5", alpha=0.35)
axes[1].set_title("Annual Labeled Fraud Rate (%)", fontsize=11, fontweight="bold")
axes[1].set_ylabel("Fraud Rate (%)")
axes[1].tick_params(axis="x", rotation=45)
plt.tight_layout()
plt.savefig(os.path.join(CHARTS_DIR, "02_annual_trends_and_fraud_rate.png"), dpi=160)
plt.close()

fig, axes = plt.subplots(1, 2, figsize=(13, 5))
sns.barplot(data=df_channel, x="use_chip", y="fraud_rate_pct", hue="use_chip", palette="Reds_r", legend=False, ax=axes[0])
axes[0].set_title("Fraud Rate by Payment Channel", fontsize=12, fontweight="bold")
axes[0].set_xlabel("")
axes[0].set_ylabel("Fraud Rate (%)")
for idx, row in df_channel.iterrows():
    axes[0].text(idx, row["fraud_rate_pct"] + 0.02, f"{row['fraud_rate_pct']:.3f}%\n({int(row['fraud_count']):,})", ha="center", fontsize=9)

axes[1].plot(df_hourly["transaction_hour"], df_hourly["fraud_rate_pct"], marker="o", color="#7C3AED", linewidth=2.2)
axes[1].axvspan(0, 5, color="#EDE9FE", alpha=0.6, label="Night Hours (00:00-05:00)")
axes[1].set_title("Fraud Rate by Hour of Day (0-23)", fontsize=12, fontweight="bold")
axes[1].set_xlabel("Hour of Day")
axes[1].set_ylabel("Fraud Rate (%)")
axes[1].set_xticks(range(0, 24, 2))
axes[1].legend()
plt.tight_layout()
plt.savefig(os.path.join(CHARTS_DIR, "03_channel_and_hourly_fraud.png"), dpi=160)
plt.close()

fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
top_states = df_states.head(10).sort_values("fraud_rate_pct")
axes[0].barh(top_states["merchant_state"], top_states["fraud_rate_pct"], color="#EA580C")
axes[0].set_title("Top 10 States/Channels by Fraud Rate (>=1k Tx)", fontsize=11, fontweight="bold")
axes[0].set_xlabel("Fraud Rate (%)")

top_mcc = df_mcc.head(10).sort_values("fraud_rate_pct")
short_mcc = top_mcc["mcc_description"].str.slice(0, 32)
axes[1].barh(short_mcc, top_mcc["fraud_rate_pct"], color="#0D9488")
axes[1].set_title("Top 10 Merchant Categories by Fraud Rate (>=1k Tx)", fontsize=11, fontweight="bold")
axes[1].set_xlabel("Fraud Rate (%)")
plt.tight_layout()
plt.savefig(os.path.join(CHARTS_DIR, "04_geography_and_mcc_fraud.png"), dpi=160)
plt.close()

fig, ax = plt.subplots(figsize=(10, 8))
sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap="coolwarm", center=0, linewidths=0.5, ax=ax)
ax.set_title("Pearson Correlation Matrix (1,219 Active Customers)", fontsize=12, fontweight="bold")
plt.tight_layout()
plt.savefig(os.path.join(CHARTS_DIR, "05_customer_correlation_heatmap.png"), dpi=160)
plt.close()

# ==============================================================================
# 6. Console Summary Output
# ==============================================================================
print("\n" + "=" * 70)
print("1. SUMMARY STATISTICS (13.3M TRANSACTIONS)")
print("=" * 70)
print(df_tx_stats.to_string(index=False))

print("\n" + "=" * 70)
print("2. PURCHASE DISTRIBUTION SHAPE & OUTLIERS (UNBIASED SAMPLE)")
print("=" * 70)
print(df_dist.to_string(index=False))

print("\n" + "=" * 70)
print("3. ANNUAL TRENDS (2010 - 2019)")
print("=" * 70)
print(df_trends.to_string(index=False))

print("\n" + "=" * 70)
print("4. EXACT HYPOTHESIS TESTS (ALL 8,914,963 LABELED TRANSACTIONS)")
print("=" * 70)
print(df_tests.to_string(index=False))
print("\nWeekend vs Weekday Fraud:")
print(df_weekend.to_string(index=False))

print("\n" + "=" * 70)
print(f"5. CUSTOMERS: {len(df_customers)} Total | {len(df_active)} Active | {len(df_customers) - len(df_active)} Inactive")
print("=" * 70)
print(f"Saved 12 CSV reports to: {STATS_DIR}")
print(f"Saved 5 EDA charts  to: {CHARTS_DIR}")
print("Done!")

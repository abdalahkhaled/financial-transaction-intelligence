# Stage 4: Exploratory Data Analysis (EDA) & Feature Engineering

Welcome to **Stage 4** of the *Financial Transaction Intelligence Platform*.  
This folder connects directly to the Gold Star Schema (`FinancialDW.gold` built in Stages 1–3) to validate data quality, run statistical hypothesis tests, visualize risk & spending patterns, and engineer clean customer/transaction features for **Stage 5 (`03_Data_Mining`)**.

---

## Folder Structure

```text
02_EDA_and_Feature_Engineering/
├── README.md                                  # You are here — full Stage 4 guide
├── eda_statistics.py                          # Main SQL -> Stats -> Feature Engineering -> Charts script
├── EDA_and_Feature_Engineering.ipynb          # Executed interactive Jupyter Notebook (tables + embedded charts)
├── charts/                                    # 5 publication-quality EDA PNG charts
│   ├── 01_amount_distribution_and_outliers.png
│   ├── 02_annual_trends_and_fraud_rate.png
│   ├── 03_channel_and_hourly_fraud.png
│   ├── 04_geography_and_mcc_fraud.png
│   └── 05_customer_correlation_heatmap.png
├── stats_output/                              # 12 clean CSV statistical tables & engineered customer marts
│   ├── 01_summary_statistics.csv              # Purchases vs Refunds + Fraud/Legit/Unlabeled (13.3M rows)
│   ├── 02_distributions_outliers.csv          # Mean, Median, IQR, P95, P99, Skewness, Kurtosis, Outliers %
│   ├── 03_annual_trends.csv                   # Yearly volume, ticket size, fraud rate & YoY growth (2010-2019)
│   ├── 04_relationships_correlation.csv       # Pearson correlation matrix (1,219 active customers)
│   ├── 05_hourly_fraud.csv                    # Fraud rate by hour of day (0-23)
│   ├── 06_weekend_fraud.csv                   # Weekend vs Weekday fraud rate
│   ├── 07_channel_fraud.csv                   # Online vs Chip vs Swipe fraud breakdown
│   ├── 08_state_fraud_top15.csv               # High-risk merchant states/channels (>=1k labeled tx)
│   ├── 09_mcc_fraud_top15.csv                 # High-risk merchant categories (>=1k labeled tx)
│   ├── 10_clean_mining_features_active.csv    # 1,219 active customers + engineered & Z-score scaled features
│   ├── 11_all_customers_profile.csv           # All 2,000 customers (1,219 active + 781 inactive)
│   └── 12_hypothesis_tests.csv                # Exact Welch's t-test & Chi-Square + Cramer's V
```

> **Note on SQL Extraction Scripts:** The shared SQL validation and mart extraction queries live in [`../03_Data_Mining/sql/`](../03_Data_Mining/sql/) so there is a single source of truth across Stage 4 and Stage 5.

---

## How to Run From Scratch

1. Make sure **`FinancialDW`** is restored or built in SQL Server (see [`../Data_Engineering_Package/03_Database_and_Schema/README_Restore_FinancialDW.md`](../Data_Engineering_Package/03_Database_and_Schema/README_Restore_FinancialDW.md)).
2. Install Python dependencies from the repo root:
   ```bash
   pip install -r ../requirements.txt
   ```
3. *(Optional)* Set your SQL Server instance name if it is not `.\SQLEXPRESS`:
   ```powershell
   $env:BIDM_SQL_SERVER = "localhost"
   ```
4. Run the full statistical & visual EDA pipeline:
   ```bash
   python eda_statistics.py
   ```
5. Open or re-execute the notebook:
   ```bash
   python -m jupyter nbconvert --to notebook --execute EDA_and_Feature_Engineering.ipynb --inplace
   ```

---

## Key Takeaways at a Glance

- **Dataset Scale:** `13,305,915` transactions (`$571.84M` net volume, `2010-01-01` to `2019-10-31`); `2019` contains Jan–Oct only.
- **Label Coverage:** `8,914,963` labeled (`13,332` Fraud = `0.15%`, `8,901,631` Legit) + `4,390,952` Unlabeled (`NULL`).
- **Refunds:** `660,049` transactions (`4.96%`, average `-$102.29`), excluded from purchase-only averages.
- **Online Risk Dominance:** `Online Transaction` has a **`0.841%` fraud rate** (`8,779` cases = **65.85% of all fraud**), confirmed by Chi-Square ($\chi^2 = 38,468.72, p < 10^{-300}$).
- **Fraud Ticket Size:** Fraud averages **`$110.23`** vs. **`$42.85`** for Legit (Welch's $t = 36.40, p = 1.18 \times 10^{-276}$).
- **Anomalies:** `Italy` shows **`65.04%`** fraud (`3,061 / 4,706`), and electronics/computers/precious metals exceed `6%`–`10%`.
- **Customer Base:** Only **`1,219` of `2,000` customers** (`60.95%`) ever transacted; `781` (`39.05%`) are completely inactive and separated before K-Means clustering in Stage 5.

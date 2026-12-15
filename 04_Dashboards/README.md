# Stage 6: Interactive BI & ML Decision Dashboards

This folder contains the **FTIP (Financial Transaction Intelligence Platform)** interactive web dashboard built with **Streamlit + Plotly**, connected live to **`FinancialDW.gold`** in Microsoft SQL Server and integrated with the Stage 5 Data Mining models.

> **Note on Power BI (`.pbix`):** Because the Power BI report file exceeds GitHub's size limit when bundled with cached warehouse snapshots, it is shared separately via Drive alongside `FinancialDW.bak`. Both Power BI and the Streamlit dashboard share the same `FinancialDW.gold` Pure Star Schema.

---

## Folder Structure

```text
04_Dashboards/
├── README.md           # You are here — architecture, views & setup guide
├── app.py              # Full 5-page Streamlit + Plotly BI & ML Decision Dashboard
└── requirements.txt    # Dashboard-specific Python dependencies
```

---

## Dashboard Capabilities & Pages

The dashboard supports **🌙 Dark Mode / ☀️ Light Mode** switching and **Global Slicers** (Fiscal Years, Quarter, Payment Channel, Card Type, and Audit Status) across Pages `01`–`04`:

1. **`01 | Executive Overview`**
   - 5 KPI cards: Total Transactions, Net Volume, Avg Ticket, Fraud Rate, and Refund Rate.
   - Monthly Net Volume vs. Transaction Count dual-axis trend, Volume Share by Card Type (donut), Payment Channel Migration by Year (`Swipe` → `Chip` → `Online`), and Gross-to-Net Waterfall breakdown.
2. **`02 | Fraud & Risk Intelligence`**
   - Confirmed Fraud Cases, Fraud Exposure (`$`), Avg Fraud vs. Legit Ticket severity multiplier.
   - Fraud Rate by Channel & Card Type, Top 10 High-Risk Merchant Categories (MCC), Day-of-Week × Hour-of-Day Fraud Heatmap, Top Decline/Error Reasons, and Top-20 High-Severity Fraud Audit Log.
3. **`03 | Customers & Segments`**
   - Annual Income vs. Spend scatter colored by K-Means Behavioral Segments (`customer_segments_complete_2000.csv`) or Credit Score Tier.
   - Avg Purchase Ticket by Credit Score Tier boxplot, Segment Profile comparison table (`N = 2,000` cardholders), Channel Adoption by Age Cohort, and EMV Chip Coverage.
4. **`04 | Geo & Merchant Footprint`**
   - US State Choropleth map of physical POS volume, Cardholder Income Geo-Scatter (`latitude`/`longitude`), Top 20 Merchant Categories Treemap, and Top 15 US Cities by physical sales.
5. **`05 | ML Models & Decision Lab`** *(reads Stage 5 outputs from `../03_Data_Mining/outputs/`)*
   - Out-of-time 2019 Test KPIs (`Precision`, `Recall@2K`, `ROC-AUC`, `PR-AUC`, `Calibrated Brier`).
   - Top 12 Permutation Importance drivers, Snapshot-Leakage Ablation comparison, interactive **Threshold & Alert Volume Trade-Off Simulator**, High-Lift Fraud Association Rules, and a **Real-Time Transaction Risk Scoring Engine** (`fraud_model_final.joblib` returning both Raw Risk Score and Isotonic-Calibrated Probability).

---

## Data & Artifact Connections

| Source | Default Location / Target | Notes |
|---|---|---|
| **Data Warehouse** | `.\SQLEXPRESS` / `FinancialDW` (`gold`) | Override via `$env:BIDM_SQL_SERVER` |
| **ML Artifacts** | `../03_Data_Mining/outputs/` *(or `./outputs/`)* | Automatically discovers `metrics.json`, `permutation_importance.csv`, `association_rules_fraud.csv`, `threshold_cost_table.csv`, `customer_segments_complete_2000.csv`, `fraud_model_final.joblib` |
| **Custom Brand Logo** | `./logo.png` or `./assets/logo_{dark,light}.png` *(optional)* | Falls back automatically to the built-in FTIP SVG shield logo |

---

## How to Run Locally

1. Ensure **`FinancialDW`** is running in SQL Server (see [`../Data_Engineering_Package/03_Database_and_Schema/README_Restore_FinancialDW.md`](../Data_Engineering_Package/03_Database_and_Schema/README_Restore_FinancialDW.md)) and **ODBC Driver 17 for SQL Server** is installed.
2. Install dependencies:
   ```powershell
   cd 04_Dashboards
   pip install -r requirements.txt
   ```
3. *(Optional)* If your SQL Server instance is not `.\SQLEXPRESS` (for example `localhost` or `.\MSSQLSERVER01`):
   ```powershell
   $env:BIDM_SQL_SERVER = "localhost"
   ```
4. Launch the dashboard:
   ```powershell
   streamlit run app.py
   ```
5. Open the local URL shown in your terminal (usually `http://localhost:8501`).

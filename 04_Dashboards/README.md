# Stage 6: Interactive BI & ML Decision Dashboards

This folder contains the **FTIP (Financial Transaction Intelligence Platform)** interactive web dashboard built with **Streamlit + Plotly**, designed with a **dual-source architecture**:
- **Local Live SQL Mode (`● FinancialDW Live`):** Connects directly to **`FinancialDW.gold`** (`13,305,915` rows) in Microsoft SQL Server when running locally on Windows.
- **Cloud Snapshot Mode (`● Cloud Snapshot Mode`):** Automatically falls back to pre-aggregated Parquet & JSON snapshots (`04_Dashboards/cache/`, `7.94 MB` total) when SQL Server is unavailable or when hosted on **Streamlit Community Cloud** (Linux).

Both modes integrate live with the Stage 5 Data Mining artifacts in `../03_Data_Mining/outputs/`.

> **Live Deployments & Files:**
> - **Streamlit Interactive Web App:** [Open Live Streamlit Dashboard](https://financial-transaction-intelligence-brhdzxz38gzmobpexdo6qb.streamlit.app/)
> - **Power BI Interactive Report:** [Open Live Power BI Dashboard](https://app.powerbi.com/view?r=eyJrIjoiY2Y0MTVjYzQtNWQ5ZS00NjAwLTk4NWItNTY0YWVmM2QxMDYwIiwidCI6ImVhZjYyNGM4LWEwYzQtNDE5NS04N2QyLTQ0M2U1ZDc1MTZjZCIsImMiOjh9)
> - **Power BI `.pbix` & `FinancialDW.bak`:** [Google Drive Deliverables Folder](https://drive.google.com/drive/folders/1_dLo3-LjtM6DREf_w8OVtJhlzuxJtZFw)
> Both Power BI and the Streamlit dashboard share the same `FinancialDW.gold` Pure Star Schema.

---

## Folder Structure

```text
04_Dashboards/
├── README.md           # You are here — architecture, views, snapshot cache & deployment guide
├── app.py              # Full 5-page Streamlit + Plotly BI & ML Decision Dashboard
├── build_cache.py      # Exports lightweight Parquet/JSON snapshots from FinancialDW.gold
├── requirements.txt    # Dashboard-specific Python dependencies (includes pyarrow)
└── cache/              # Pre-aggregated snapshots (~7.9 MB) for Cloud & offline execution
    ├── snap_cube.parquet
    ├── snap_mcc.parquet
    ├── snap_heatmap.parquet
    ├── snap_errors.parquet
    ├── snap_audit_top.parquet
    ├── snap_customers_base.parquet
    ├── snap_customer_activity.parquet
    ├── snap_age_channel.parquet
    ├── snap_cards_dim.parquet
    ├── snap_card_usage.parquet
    ├── snap_geo_state.parquet
    ├── snap_geo_city.parquet
    └── snap_dim_values.json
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
| **Live Data Warehouse** | `.\SQLEXPRESS` / `FinancialDW` (`gold`) | Used automatically on Windows when SQL Server responds; override instance via `$env:BIDM_SQL_SERVER` |
| **Cloud Snapshot Cache** | `./cache/snap_*.parquet`, `./cache/snap_dim_values.json` | Used automatically on Linux/Streamlit Cloud or whenever SQL Server is offline (`BIDM_DATA_MODE=snapshot` forces it locally) |
| **ML Artifacts** | `../03_Data_Mining/outputs/` *(or `./outputs/`)* | Discovers `metrics.json`, `permutation_importance.csv`, `association_rules_fraud.csv`, `threshold_cost_table.csv`, `customer_segments_complete_2000.csv`, `fraud_model_final.joblib` |
| **Custom Brand Logo** | `./logo.png` or `./assets/logo_{dark,light}.png` *(optional)* | Falls back automatically to the built-in FTIP SVG shield logo |

---

## How to Run Locally

1. Install dependencies:
   ```powershell
   cd 04_Dashboards
   pip install -r requirements.txt
   ```
2. **With Live SQL Server (optional):** Ensure **`FinancialDW`** is running in SQL Server (see [`../Data_Engineering_Package/03_Database_and_Schema/README_Restore_FinancialDW.md`](../Data_Engineering_Package/03_Database_and_Schema/README_Restore_FinancialDW.md)) with **ODBC Driver 17 for SQL Server**.
   - If your SQL Server instance is not `.\SQLEXPRESS` (e.g., `localhost` or `.\MSSQLSERVER01`):
     ```powershell
     $env:BIDM_SQL_SERVER = "localhost"
     ```
   - To force Snapshot Mode locally without querying SQL Server:
     ```powershell
     $env:BIDM_DATA_MODE = "snapshot"
     ```
3. Launch the dashboard:
   ```powershell
   streamlit run app.py
   ```
4. Open the local URL shown in your terminal (usually `http://localhost:8501`).

---

## Deploying to Streamlit Community Cloud

When deploying this repository on **Streamlit Community Cloud**:
- **Repository:** `abdalahkhaled/financial-transaction-intelligence`
- **Branch:** `main`
- **Main file path:** `04_Dashboards/app.py`
- Streamlit automatically installs `04_Dashboards/requirements.txt`, detects the Linux container environment without `BIDM_SQL_SERVER`, and serves the dashboard instantaneously in **Cloud Snapshot Mode** from `04_Dashboards/cache/`.

To regenerate the snapshots after any warehouse ETL refresh (locally on Windows with SQL Server running):
```powershell
cd 04_Dashboards
Remove-Item cache\snap_*
python build_cache.py
```

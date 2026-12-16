# Financial Transaction Intelligence Platform (FTIP)

An end-to-end **Data Engineering, OLAP, Exploratory Data Analysis, Machine Learning, and Business Intelligence** capstone platform built on **13,305,915 financial transactions**, **2,000 cardholders**, **6,146 payment cards**, **109 merchant categories**, and **8,914,963 labeled fraud records** (`2010–2019`).

---

## Live Dashboards, Deliverables & Final Documentation

| Resource | Purpose | Access |
|---|---|---|
| **Streamlit Web App** | 5-page interactive BI & ML Decision Lab (Dual Live SQL / Cloud Snapshot mode) | [Open Live Streamlit Dashboard](https://financial-transaction-intelligence-brhdzxz38gzmobpexdo6qb.streamlit.app/) |
| **Power BI Dashboard** | Executive interactive BI report connected to the `FinancialDW.gold` Star Schema | [Open Live Power BI Dashboard](https://app.powerbi.com/view?r=eyJrIjoiY2Y0MTVjYzQtNWQ5ZS00NjAwLTk4NWItNTY0YWVmM2QxMDYwIiwidCI6ImVhZjYyNGM4LWEwYzQtNDE5NS04N2QyLTQ0M2U1ZDc1MTZjZCIsImMiOjh9) |
| **Google Drive Folder** | Power BI source file (`.pbix`) & full SQL Server backup (`FinancialDW.bak`, ~3.58 GB) | [Open Google Drive Deliverables](https://drive.google.com/drive/folders/1_dLo3-LjtM6DREf_w8OVtJhlzuxJtZFw) |
| **Final Documentation** | Complete indexed project report (Business Problem → Architecture → ML → Recommendations) | [Read Markdown](docs/Final_Documentation.md) · [Download PDF](docs/Final_Documentation.pdf) |

---

## Project Architecture & Completed Stages

| Stage | Module | Headline Results & Artifacts |
|---|---|---|
| **Stages 1–3** | [`Data_Engineering_Package/`](Data_Engineering_Package/README.md) | Medallion ETL (`Bronze → Silver → Gold`) loading **13,305,915** rows into SQL Server **Pure Star Schema** (`FinancialDW.gold`, 5 Dimensions + 6 covering indexes); verified **ROLAP** (`Slice`, `Dice`, `Roll-Up`, `Drill-Down`, `PIVOT`) |
| **Stage 4** | [`02_EDA_and_Feature_Engineering/`](02_EDA_and_Feature_Engineering/README.md) | Statistical audit (`\$571.84M` net volume, `4.96%` refunds, `0.15%` labeled fraud rate); Welch's $t$-test & $\chi^2$ validation; **12 CSV tables**, **5 charts**, and clean behavioral feature marts |
| **Stage 5** | [`03_Data_Mining/`](03_Data_Mining/README.md) | **K-Means (`k = 4`)** behavioral segmentation (`1,219` active + `781` inactive cardholders) & **leak-free `HistGradientBoosting` + 2018 Isotonic Calibration** (`PR-AUC 0.684`, `ROC-AUC 0.999`, `80.4%` precision, `87.6%` Recall@2K) |
| **Stage 6** | [`04_Dashboards/`](04_Dashboards/README.md) | Production **Streamlit + Plotly** 5-page app (Dark/Light mode, live `fraud_model_final.joblib` scorer, threshold simulator, `7.94 MB` Parquet snapshot cache) + **Power BI** executive suite |

---

## Executive Highlights

- **Online Risk Dominance:** `Online Transaction` accounts for `11.7%` of labeled volume yet drives **`65.85%` of all fraud** (`8,779` cases, `0.841%` rate — **8.5×** higher than EMV Chip and **28.5×** higher than Swipe).
- **Inactivity Opportunity:** **`781` of `2,000` cardholders (`39.05%`)** have zero transactions over 10 years and are separated cleanly from active behavioral clusters as a prime reactivation cohort.
- **Temporal ML Integrity:** Removing `7` current-snapshot customer attributes prevented look-ahead leakage while retaining **`0.684` PR-AUC** (`TP = 890`, `FP = 217` at `0.9875`; **`92.8%` recall** at the `0.95` cost-optimal operating threshold).
- **Synthetic Data Governance:** Ablation audits proved `100%` of `2019` test fraud (`1,360` cases) concentrates in `merchant_state = 'Italy'` (`65.04%` historical fraud rate — a documented IBM TabFormer synthetic generator pattern), informing strict production guardrails.

---

## Repository Structure

```text
financial-transaction-intelligence/
├── README.md                               # Project overview, live links & setup guide
├── requirements.txt                        # Root Python dependencies (>= minimum versions)
├── .gitignore                              # Excludes *.bak, raw *.parquet, local stage reports
│
├── docs/                                   # Unified Final Project Documentation
│   ├── Final_Documentation.md              # Full indexed capstone documentation (GitHub view)
│   └── Final_Documentation.pdf             # Formatted A4 PDF deliverable
│
├── Data_Engineering_Package/               # Stages 1–3: ETL, Star Schema, SQL & OLAP
│   ├── README.md
│   ├── 01_ETL_Pipeline/full_etl_pipeline.py
│   ├── 02_SQL_Queries/                     # 01_ddl_schema.sql, 02_indexing.sql, 03_olap_operations.sql
│   ├── 03_Database_and_Schema/             # FinancialDW_Full_Schema.sql & restore guide
│   └── 04_Architecture_and_Designs/        # Star Schema, Medallion & OLAP diagrams
│
├── 02_EDA_and_Feature_Engineering/         # Stage 4: Statistical Audit & Feature Marts
│   ├── README.md
│   ├── eda_statistics.py
│   ├── EDA_and_Feature_Engineering.ipynb
│   ├── charts/                             # 5 high-resolution EDA charts (.png)
│   └── stats_output/                       # 12 statistical & customer feature CSVs
│
├── 03_Data_Mining/                         # Stage 5: Segmentation, Fraud ML & Audits
│   ├── README.md
│   ├── BIDM_Model_Card.md
│   ├── requirements.txt
│   ├── run_all.ps1
│   ├── sql/                                # 02_customer_mart.sql, 03_fraud_extract.sql
│   ├── src/                                # K-Means, final no-snapshot HistGB, ablations, demo
│   ├── tests/                              # Offline unit & artifact integrity tests
│   ├── charts/                             # 6 Stage 5 visualizations (.png)
│   └── outputs/                            # fraud_model_final.joblib, segments, metrics & insights
│
└── 04_Dashboards/                          # Stage 6: Interactive BI & ML Decision App
    ├── README.md
    ├── app.py                              # 5-page Streamlit + Plotly app
    ├── build_cache.py                      # SQL -> Parquet Cloud Snapshot builder
    ├── requirements.txt
    └── cache/                              # 13 pre-aggregated Parquet/JSON snapshots (7.94 MB)
```

---

## Quick Start Guide

### 1. Run the Dashboard Offline / Cloud Snapshot Mode (No SQL Server Required)
```powershell
pip install -r 04_Dashboards/requirements.txt
cd 04_Dashboards
streamlit run app.py
```

### 2. Verify Stage 5 Data Mining Models & Tests Offline
```powershell
cd 03_Data_Mining
python tests\test_feature_logic.py
python src\predict_demo.py
```

### 3. Restore or Rebuild `FinancialDW` Locally (Optional Full Warehouse Mode)
- **Fastest (Restore Backup):** Download `FinancialDW.bak` from the [Google Drive Deliverables Folder](https://drive.google.com/drive/folders/1_dLo3-LjtM6DREf_w8OVtJhlzuxJtZFw) and follow [`README_Restore_FinancialDW.md`](Data_Engineering_Package/03_Database_and_Schema/README_Restore_FinancialDW.md).
- **Rebuild From Raw Kaggle Files:** Install `pip install -r requirements.txt`, execute [`01_ddl_schema.sql`](Data_Engineering_Package/02_SQL_Queries/01_ddl_schema.sql), run [`full_etl_pipeline.py`](Data_Engineering_Package/01_ETL_Pipeline/full_etl_pipeline.py), apply [`02_indexing.sql`](Data_Engineering_Package/02_SQL_Queries/02_indexing.sql), then run `eda_statistics.py` and `03_Data_Mining/run_all.ps1`.

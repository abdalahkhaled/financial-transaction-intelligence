# Financial Transaction Intelligence Platform (BIDM Capstone Project)

An end-to-end **Data Engineering, Business Intelligence, OLAP, and Data Mining** platform built on the Kaggle *Financial Transactions Dataset* (**13,305,915 transactions**, 2,000 customers, 6,146 cards, 109 MCC categories, and 8,914,963 fraud labels).

---

## Repository Structure

```text
financial-transaction-intelligence/
├── Data_Engineering_Package/               # ✅ COMPLETED (Stages 1–3)
│   ├── 01_ETL_Pipeline/
│   │   └── full_etl_pipeline.py            # End-to-end chunked Python ETL -> SQL Server
│   ├── 02_SQL_Queries/
│   │   ├── 01_ddl_schema.sql               # Star Schema DDL (FinancialDW.gold)
│   │   ├── 02_indexing.sql                 # 6 Covering Non-Clustered Indexes
│   │   └── 03_olap_operations.sql          # Slice, Dice, Roll-Up, Drill-Down, Pivot (ROLAP)
│   ├── 03_Database_and_Schema/
│   │   ├── FinancialDW_Full_Schema.sql     # Complete schema + indexes script
│   │   └── README_Restore_FinancialDW.md   # How to restore FinancialDW.bak in SSMS
│   ├── 04_Architecture_and_Designs/
│   │   ├── Star_Schema_Design.pdf          # Conformed 5-Dimension Star Schema
│   │   ├── Medallion_Architecture.pdf      # Bronze -> Silver -> Gold data flow
│   │   ├── Dataset_Profiling_Report.pdf    # Phase 1 data audit report
│   │   └── OLAP_Operations_Report.{png,pdf}# Verified OLAP queries & SQL Server outputs
│   └── 05_Reports/
│       └── Full_Data_Engineering_Report.pdf# Complete DE & OLAP technical report
│
├── 02_EDA_and_Feature_Engineering/         # 🔜 NEXT (Stage 4)
│   ├── README.md
│   └── sql_connector_starter.py            # Ready-to-run SQL Server -> Pandas starter
│
├── 03_Data_Mining/                         # 🔜 UPCOMING (Stage 5)
│   └── README.md                           # Clustering & Fraud Classification guidelines
│
├── 04_Dashboards/                          # 🔜 UPCOMING (Stage 6)
│   └── README.md                           # Power BI (.pbix) & Streamlit + Plotly
│
├── .gitignore                              # Excludes *.bak, raw CSV/JSON, & cache files
└── requirements.txt                        # Python dependencies
```

---

## Data Warehouse Summary (`FinancialDW.gold`)

- **Architecture:** Medallion Flow (`Bronze → Silver → Gold`) + **Pure Star Schema**
- **OLAP Server Architecture:** **ROLAP** (with SQL Server Specialized SQL extensions `ROLLUP`, `PIVOT`, and covering `INCLUDE` indexes)
- **Fact Table:** `gold.Fact_Transactions` (**13,305,915 rows** — 1 row per transaction)
- **Dimensions:** `Dim_Customer` (2,000), `Dim_Card` (6,146), `Dim_Date` (3,591 days, 2010–2019), `Dim_Merchant` (MCC-enriched), `Dim_Location` (25,425 unique locations)
- **Fraud Distribution:** `13,332` Fraud (`0.15%`) | `8,901,631` Legit | `4,390,952` Unlabeled (`NULL`)

---

## Setup Guide for Team Members

### Option A: Restore the Pre-Built Database (Fastest)
> Note: Because `FinancialDW.bak` (~3.58 GB) exceeds GitHub's 100 MB file limit, share/download it separately (e.g., Google Drive / OneDrive), then follow [`README_Restore_FinancialDW.md`](Data_Engineering_Package/03_Database_and_Schema/README_Restore_FinancialDW.md).

### Option B: Rebuild `FinancialDW` From Raw Kaggle Files
1. Install Python packages:
   ```bash
   pip install -r requirements.txt
   ```
2. Run `Data_Engineering_Package/02_SQL_Queries/01_ddl_schema.sql` in SSMS.
3. Update `DATA_DIR` in `Data_Engineering_Package/01_ETL_Pipeline/full_etl_pipeline.py` and run it.
4. Run `Data_Engineering_Package/02_SQL_Queries/02_indexing.sql` in SSMS.
5. Start EDA using `02_EDA_and_Feature_Engineering/sql_connector_starter.py`!

## Project status
- Stages 1-3 Data Engineering: complete (star schema, ETL, OLAP).
- Stage 4 EDA: complete, executed notebook in 02_EDA_and_Feature_Engineering.
- Stage 5 Data Mining: complete, fraud classification (final PR-AUC 0.684) and K-Means customer segmentation (k=4) in 03_Data_Mining, with reports, outputs and final model.
- Stage 6 Dashboards: in progress by dashboard team.
- Stage 7 Insights and recommendations: in progress.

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
├── 02_EDA_and_Feature_Engineering/         # ✅ COMPLETED (Stage 4)
│   ├── README.md                           # Stage 4 guide & key findings
│   ├── eda_statistics.py                   # SQL -> Stats, Hypothesis Tests, Features & Charts
│   ├── EDA_and_Feature_Engineering.ipynb   # Executed EDA notebook (tables + embedded charts)
│   ├── charts/                             # 5 high-resolution EDA visualizations (.png)
│   └── stats_output/                       # 12 CSV statistical & feature-mart tables
│
├── 03_Data_Mining/                         # ✅ COMPLETED (Stage 5)
│   ├── README.md                           # Stage 5 architecture, results & execution guide
│   ├── sql/                                # SQL extracts (customer mart & labeled fraud)
│   ├── src/                                # K-Means, final no-snapshot HistGB, ablations, insights & demo
│   ├── outputs/                            # Segments, metrics, final model, insights & enhancements
│   ├── reports/                            # Fraud + segmentation reports (PDF/MD), appendix & charts
│   ├── tests/                              # Offline feature & artifact integrity tests
│   ├── BIDM_Model_Card.md                  # Final model card
│   ├── requirements.txt                    # Stage 5 dependencies
│   └── run_all.ps1                         # One-script rerun from restored warehouse
│
├── 04_Dashboards/                          # ✅ COMPLETED (Stage 6)
│   ├── README.md                           # Dashboard architecture, 5 views & launch guide
│   ├── app.py                              # Interactive 5-page Streamlit + Plotly BI & ML Dashboard
│   └── requirements.txt                    # Dashboard dependencies
│
├── .gitignore                              # Excludes *.bak, raw CSV/JSON, & cache files
└── requirements.txt                        # Pinned Python dependencies
```

---

## Data Warehouse Summary (`FinancialDW.gold`)

- **Architecture:** Medallion Flow (`Bronze → Silver → Gold`) + **Pure Star Schema**
- **OLAP Server Architecture:** **ROLAP** (with SQL Server Specialized SQL extensions `ROLLUP`, `PIVOT`, and covering `INCLUDE` indexes)
- **Fact Table:** `gold.Fact_Transactions` (**13,305,915 rows** — 1 row per transaction)
- **Dimensions:** `Dim_Customer` (2,000), `Dim_Card` (6,146), `Dim_Date` (3,591 days, 2010–2019), `Dim_Merchant` (MCC-enriched), `Dim_Location` (25,425 unique locations)
- **Fraud Distribution:** `13,332` Fraud (`0.15% of the 8,914,963 labelled transactions`) | `8,901,631` Legit | `4,390,952` Unlabeled (`NULL`)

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
5. Run `python 02_EDA_and_Feature_Engineering/eda_statistics.py` to regenerate all EDA statistics, feature marts, and charts!


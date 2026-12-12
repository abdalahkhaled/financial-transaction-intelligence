# Financial Transaction Intelligence Platform — Data Engineering Deliverables (Stages 1–3)

This folder contains the complete, verified Data Engineering, Data Warehousing, and OLAP deliverables for the BIDM Capstone Project.

## Folder Structure

- **`01_ETL_Pipeline/`**
  - `full_etl_pipeline.py` — Complete end-to-end Python ETL pipeline (Extract, Transform, Load, Post-Load Verification) with English comments.
- **`02_SQL_Queries/`**
  - `01_ddl_schema.sql` — DDL statements to create `FinancialDW`, `gold` schema, 5 Dimensions, and `Fact_Transactions`.
  - `02_indexing.sql` — 6 covering Non-Clustered Indexes for fast OLAP and BI queries.
  - `03_olap_operations.sql` — All 5 OLAP operations (`Slice`, `Dice`, `Roll-Up`, `Drill-Down`, `Pivot`) with ROLAP architecture justification.
- **`03_Database_and_Schema/`**
  - `FinancialDW.bak` — Full SQL Server backup of `FinancialDW` (13,305,915 fact rows + 5 dimensions + indexes).
  - `FinancialDW_Full_Schema.sql` — Consolidated schema & indexing script.
  - `README_Restore_FinancialDW.md` — Step-by-step instructions to restore `FinancialDW.bak` in SSMS.
- **`04_Architecture_and_Designs/`**
  - `Star_Schema_Design.pdf` — Final refined Star Schema diagram.
  - `Medallion_Architecture.pdf` — Medallion layers diagram (Bronze → Silver → Gold).
  - `OLAP_Operations_Report.png` & `.pdf` — Visual report of the 5 OLAP SQL queries, business questions, and verified outputs.
  - `Dataset_Profiling_Report.pdf` — Phase 1 dataset profiling & audit summary.
- **`05_Reports/`**
  - `Full_Data_Engineering_Report.pdf` — Complete Data Engineering & OLAP report from Business Problem to ROLAP justification and Initial Insights.

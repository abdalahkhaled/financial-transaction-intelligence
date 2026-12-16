# How to Restore `FinancialDW.bak` in SQL Server Management Studio (SSMS)

1. Download **`FinancialDW.bak`** (~3.58 GB) from the project deliverables folder: [Google Drive — Database & Power BI Files](https://drive.google.com/drive/folders/1_dLo3-LjtM6DREf_w8OVtJhlzuxJtZFw).
2. Open **SQL Server Management Studio (SSMS)** and connect to your SQL Server instance (`.\SQLEXPRESS` or local instance).
3. Right-click **Databases** in Object Explorer -> **Restore Database...**
4. Under **Source**, select **Device** -> click **...** -> click **Add** -> browse to `FinancialDW.bak`.
5. Click **OK** to restore the full Data Warehouse (`gold` schema, 5 Dimensions, 13.3M Fact rows, and all 6 covering Non-Clustered Indexes).

*(Note: Requires SQL Server 2022 / 16.x or newer, or rebuild from scratch by running `02_SQL_Queries/01_ddl_schema.sql`, `01_ETL_Pipeline/full_etl_pipeline.py`, and `02_SQL_Queries/02_indexing.sql`.)*

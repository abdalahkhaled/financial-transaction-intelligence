# How to Restore FinancialDW.bak in SQL Server Management Studio (SSMS)

1. Open **SQL Server Management Studio (SSMS)** and connect to your SQL Server instance (`.\SQLEXPRESS` or local instance).
2. Right-click **Databases** in Object Explorer -> **Restore Database...**
3. Under **Source**, select **Device** -> click **...** -> click **Add** -> browse to `FinancialDW.bak`.
4. Click **OK** to restore the full Data Warehouse (`gold` schema, 5 Dimensions, 13.3M Fact rows, and all 6 covering Non-Clustered Indexes).

*(Note: Requires SQL Server 2022 / 16.x or newer, or rebuild from scratch by running `02_SQL_Queries/01_ddl_schema.sql`, `01_ETL_Pipeline/full_etl_pipeline.py`, and `02_SQL_Queries/02_indexing.sql`.)*

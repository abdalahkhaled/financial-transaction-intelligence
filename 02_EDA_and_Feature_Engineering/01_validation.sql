USE FinancialDW;
GO

-- Expected: Fact 13,305,915 | Customer 2,000 | Card 6,146 | Date 3,591
SELECT 'Fact_Transactions' AS table_name, COUNT_BIG(*) AS row_count FROM gold.Fact_Transactions
UNION ALL SELECT 'Dim_Customer', COUNT_BIG(*) FROM gold.Dim_Customer
UNION ALL SELECT 'Dim_Card', COUNT_BIG(*) FROM gold.Dim_Card
UNION ALL SELECT 'Dim_Date', COUNT_BIG(*) FROM gold.Dim_Date
UNION ALL SELECT 'Dim_Merchant', COUNT_BIG(*) FROM gold.Dim_Merchant
UNION ALL SELECT 'Dim_Location', COUNT_BIG(*) FROM gold.Dim_Location;

-- Expected: Fraud 13,332 | Legit 8,901,631 | Unlabeled 4,390,952
SELECT fraud_status, COUNT_BIG(*) AS row_count
FROM gold.Fact_Transactions
GROUP BY fraud_status;

SELECT MIN(d.full_date) AS min_date, MAX(d.full_date) AS max_date,
       MIN(f.amount) AS min_amount, MAX(f.amount) AS max_amount,
       SUM(CAST(f.is_refund AS BIGINT)) AS refund_rows,
       SUM(CASE WHEN f.amount = 0 THEN 1 ELSE 0 END) AS zero_amount_rows
FROM gold.Fact_Transactions f
JOIN gold.Dim_Date d ON d.date_key = f.date_key;

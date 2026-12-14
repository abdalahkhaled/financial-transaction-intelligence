USE FinancialDW;
GO

-- Yearly trend + fraud rate on labeled rows only
SELECT d.[year], COUNT_BIG(*) AS txn_count, SUM(f.amount) AS total_amount,
       AVG(f.amount) AS avg_amount,
       AVG(CASE WHEN f.is_fraud IS NOT NULL THEN CAST(f.is_fraud AS FLOAT) END) AS fraud_rate_labeled
FROM gold.Fact_Transactions f
JOIN gold.Dim_Date d ON d.date_key = f.date_key
GROUP BY d.[year]
ORDER BY d.[year];

-- Channel mix and fraud concentration
SELECT f.use_chip, COUNT_BIG(*) AS txn_count,
       SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
       AVG(CASE WHEN f.is_fraud IS NOT NULL THEN CAST(f.is_fraud AS FLOAT) END) AS fraud_rate_labeled
FROM gold.Fact_Transactions f
GROUP BY f.use_chip
ORDER BY txn_count DESC;

-- Top merchant categories by value, with labeled fraud rate
SELECT TOP (20) m.mcc, m.mcc_description, COUNT_BIG(*) AS txn_count,
       SUM(f.amount) AS total_amount,
       AVG(CASE WHEN f.is_fraud IS NOT NULL THEN CAST(f.is_fraud AS FLOAT) END) AS fraud_rate_labeled
FROM gold.Fact_Transactions f
JOIN gold.Dim_Merchant m ON m.merchant_key = f.merchant_key
GROUP BY m.mcc, m.mcc_description
ORDER BY total_amount DESC;

-- State fraud rates WITH denominators (check small groups before reporting)
SELECT loc.merchant_state, COUNT_BIG(*) AS labeled_txn_count,
       SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
       AVG(CAST(f.is_fraud AS FLOAT)) AS fraud_rate_labeled
FROM gold.Fact_Transactions f
JOIN gold.Dim_Location loc ON loc.location_key = f.location_key
WHERE f.is_fraud IS NOT NULL
GROUP BY loc.merchant_state
ORDER BY fraud_rate_labeled DESC;

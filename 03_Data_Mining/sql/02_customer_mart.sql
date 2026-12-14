USE FinancialDW;
GO

-- One row per customer: K-Means input + segment profiling fields.
SELECT
    c.client_id,
    c.current_age,
    c.age_group,
    c.gender,
    c.yearly_income,
    c.per_capita_income,
    c.total_debt,
    c.credit_score,
    c.num_credit_cards,
    COUNT_BIG(*) AS txn_count,
    SUM(CASE WHEN f.is_refund = 0 THEN f.amount ELSE 0 END) AS total_spend,
    AVG(CASE WHEN f.is_refund = 0 THEN f.amount END) AS avg_amount,
    MAX(f.amount) AS max_amount,
    AVG(CASE WHEN f.use_chip LIKE '%Online%' THEN 1.0 ELSE 0 END) AS online_share,
    AVG(CASE WHEN f.use_chip LIKE '%Chip%' AND f.use_chip NOT LIKE '%Online%' THEN 1.0 ELSE 0 END) AS chip_share,
    AVG(CASE WHEN f.transaction_hour BETWEEN 0 AND 5 THEN 1.0 ELSE 0 END) AS night_share,
    AVG(CASE WHEN f.errors <> 'No Error' THEN 1.0 ELSE 0 END) AS error_rate,
    AVG(CAST(f.is_refund AS FLOAT)) AS refund_rate,
    COUNT(DISTINCT m.mcc) AS distinct_mcc_count,
    COUNT(DISTINCT f.merchant_key) AS distinct_merchant_count,
    COUNT(DISTINCT f.card_key) AS cards_used,
    DATEDIFF(DAY, MAX(d.full_date), DATEFROMPARTS(2019,10,31)) AS recency_days,
    AVG(CASE WHEN f.is_fraud IS NOT NULL THEN CAST(f.is_fraud AS FLOAT) END) AS labeled_fraud_rate,
    SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_txn_count
FROM gold.Fact_Transactions f
JOIN gold.Dim_Customer c ON c.customer_key = f.customer_key
JOIN gold.Dim_Merchant m ON m.merchant_key = f.merchant_key
JOIN gold.Dim_Date d ON d.date_key = f.date_key
GROUP BY c.client_id, c.current_age, c.age_group, c.gender, c.yearly_income,
         c.per_capita_income, c.total_debt, c.credit_score, c.num_credit_cards;

USE FinancialDW;
GO

-- Labeled transactions only (8,914,963 rows). Export to Parquet in chunks;
-- do not load the full result into Excel.
SELECT
    f.transaction_id,
    d.full_date,
    d.[year],
    d.[month],
    d.is_weekend,
    f.transaction_hour,
    f.amount,
    f.use_chip,
    f.errors,
    f.is_refund,
    f.is_fraud,
    c.client_id,
    c.current_age,
    c.age_group,
    c.yearly_income,
    c.total_debt,
    c.credit_score,
    c.num_credit_cards,
    card.card_brand,
    card.card_type,
    card.has_chip,
    card.credit_limit,
    m.merchant_id,
    m.mcc,
    m.mcc_description,
    loc.merchant_city,
    loc.merchant_state,
    loc.is_online
FROM gold.Fact_Transactions f
JOIN gold.Dim_Date d ON d.date_key = f.date_key
JOIN gold.Dim_Customer c ON c.customer_key = f.customer_key
JOIN gold.Dim_Card card ON card.card_key = f.card_key
JOIN gold.Dim_Merchant m ON m.merchant_key = f.merchant_key
JOIN gold.Dim_Location loc ON loc.location_key = f.location_key
WHERE f.is_fraud IS NOT NULL;

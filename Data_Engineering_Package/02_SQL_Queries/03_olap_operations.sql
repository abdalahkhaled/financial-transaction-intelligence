-- ============================================================================
-- Financial Transaction Intelligence Platform
-- File 3: Stage 3 OLAP Operations (ROLAP Server Architecture)
--
-- OLAP Architecture Selection & Justification:
--   Selected Architecture: ROLAP (Relational OLAP) with Specialized SQL
--   Extensions (ROLLUP, GROUPING, PIVOT) on Microsoft SQL Server.
--   Why ROLAP over MOLAP/HOLAP:
--     1. High Volume & Cardinality: 13.3M fact rows linked to high-cardinality
--        dimensions (150K+ merchants, 25K+ locations) would cause severe MOLAP
--        cube explosion and exceed SQL Server Express storage limits.
--     2. Zero Redundant Storage: Queries execute directly against the Star
--        Schema without duplicating multi-gigabyte multidimensional cubes.
--     3. Native SQL & BI Support: SQL Server natively evaluates ROLLUP and
--        PIVOT using covering indexes, and integrates directly with Power BI.
-- ============================================================================

USE FinancialDW;
GO

-- ============================================================================
-- 1. SLICE: Filter a single dimension (Year = 2018)
-- Business Question: What is the transaction volume, gross/net spend, and
--                    fraud count across card brands during 2018?
-- ============================================================================
SELECT
    c.card_brand,
    COUNT(*)                                                AS total_transactions,
    SUM(CASE WHEN f.is_refund = 0 THEN f.amount ELSE 0 END) AS gross_purchase_amount,
    SUM(f.amount)                                           AS net_amount,
    SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END)         AS fraud_count
FROM gold.Fact_Transactions f
JOIN gold.Dim_Date d ON f.date_key = d.date_key
JOIN gold.Dim_Card c ON f.card_key = c.card_key
WHERE d.[year] = 2018
GROUP BY c.card_brand
ORDER BY net_amount DESC;
GO

-- ============================================================================
-- 2. DICE: Filter across multiple dimensions simultaneously
-- Business Question: Which top 5 Merchant Categories (MCC) lead Credit card
--                    spending in California (CA) during 2018-2019?
-- ============================================================================
SELECT TOP 5
    m.mcc,
    m.mcc_description,
    COUNT(*)                                        AS tx_count,
    SUM(f.amount)                                   AS total_amount,
    CAST(AVG(f.amount) AS DECIMAL(10, 2))           AS avg_ticket_size,
    SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count
FROM gold.Fact_Transactions f
JOIN gold.Dim_Date     d ON f.date_key     = d.date_key
JOIN gold.Dim_Card     c ON f.card_key     = c.card_key
JOIN gold.Dim_Location l ON f.location_key = l.location_key
JOIN gold.Dim_Merchant m ON f.merchant_key = m.merchant_key
WHERE d.[year] IN (2018, 2019)    -- Dimension 1: Time
  AND c.card_type = 'Credit'      -- Dimension 2: Card
  AND l.merchant_state = 'CA'     -- Dimension 3: Location
GROUP BY m.mcc, m.mcc_description
ORDER BY total_amount DESC;
GO

-- ============================================================================
-- 3. ROLL-UP: Aggregate upward along the Time hierarchy (Quarter -> Year -> Total)
-- Business Question: Summarize transaction count and net spend across
--                    quarterly, yearly, and grand total levels (2017-2018).
-- ============================================================================
SELECT
    d.[year],
    d.[quarter],
    COUNT(*)      AS tx_count,
    SUM(f.amount) AS total_amount
FROM gold.Fact_Transactions f
JOIN gold.Dim_Date d ON f.date_key = d.date_key
WHERE d.[year] IN (2017, 2018)
GROUP BY ROLLUP (d.[year], d.[quarter])
ORDER BY
    GROUPING(d.[year]),    d.[year],
    GROUPING(d.[quarter]), d.[quarter];
GO

-- ============================================================================
-- 4. DRILL-DOWN: Navigate from State summary down to ONLINE channel details
-- Business Question: Which states exhibit the highest fraud volume/rates,
--                    and which payment channel drives ONLINE fraud?
-- ============================================================================
-- Level A: State-level fraud summary
SELECT TOP 5
    l.merchant_state,
    COUNT(*)                                        AS total_tx,
    SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count,
    CAST(
        100.0 * SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.is_fraud IS NOT NULL THEN 1 ELSE 0 END), 0)
        AS DECIMAL(6, 4)
    ) AS fraud_rate_pct
FROM gold.Fact_Transactions f
JOIN gold.Dim_Location l ON f.location_key = l.location_key
GROUP BY l.merchant_state
ORDER BY fraud_count DESC;

-- Level B: Drill-down into payment channels inside 'ONLINE'
SELECT
    l.merchant_city,
    f.use_chip,
    COUNT(*)                                        AS total_tx,
    SUM(f.amount)                                   AS total_amount,
    SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_count
FROM gold.Fact_Transactions f
JOIN gold.Dim_Location l ON f.location_key = l.location_key
WHERE l.merchant_state = 'ONLINE'
GROUP BY l.merchant_city, f.use_chip
ORDER BY fraud_count DESC;
GO

-- ============================================================================
-- 5. PIVOT: Rotate card brands from rows into columns for yearly comparison
-- Business Question: Compare annual net spending across Visa, Mastercard,
--                    Amex, and Discover side-by-side (2010-2019).
-- ============================================================================
SELECT
    [year],
    ISNULL([Visa], 0)       AS Visa_Spend,
    ISNULL([Mastercard], 0) AS Mastercard_Spend,
    ISNULL([Amex], 0)       AS Amex_Spend,
    ISNULL([Discover], 0)   AS Discover_Spend
FROM (
    SELECT
        d.[year],
        c.card_brand,
        f.amount
    FROM gold.Fact_Transactions f
    JOIN gold.Dim_Date d ON f.date_key = d.date_key
    JOIN gold.Dim_Card c ON f.card_key = c.card_key
) AS SourceData
PIVOT (
    SUM(amount)
    FOR card_brand IN ([Visa], [Mastercard], [Amex], [Discover])
) AS PivotTable
ORDER BY [year];
GO

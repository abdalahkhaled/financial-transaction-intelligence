-- ============================================================================
-- Financial Transaction Intelligence Platform
-- File 2: Performance Indexing (Covering Non-Clustered Indexes)
-- Purpose:
--   Eliminate full table scans across 13.3M rows in gold.Fact_Transactions
--   during multi-dimensional ROLAP aggregations and Power BI queries.
--   INCLUDE columns enable index-only scans for common measures (amount, flags).
-- ============================================================================

USE FinancialDW;
GO

-- Time dimension join index (covers amount, fraud, and refund flags)
CREATE NONCLUSTERED INDEX IX_Fact_Date
    ON gold.Fact_Transactions (date_key)
    INCLUDE (amount, is_fraud, is_refund);

-- Customer dimension join index
CREATE NONCLUSTERED INDEX IX_Fact_Customer
    ON gold.Fact_Transactions (customer_key)
    INCLUDE (amount, is_fraud);

-- Card dimension join index
CREATE NONCLUSTERED INDEX IX_Fact_Card
    ON gold.Fact_Transactions (card_key)
    INCLUDE (amount, is_fraud);

-- Merchant dimension join index
CREATE NONCLUSTERED INDEX IX_Fact_Merchant
    ON gold.Fact_Transactions (merchant_key)
    INCLUDE (amount, is_fraud);

-- Location dimension join index
CREATE NONCLUSTERED INDEX IX_Fact_Location
    ON gold.Fact_Transactions (location_key)
    INCLUDE (amount, is_fraud);

-- Fraud status filter index for targeted Fraud Intelligence queries
CREATE NONCLUSTERED INDEX IX_Fact_Fraud
    ON gold.Fact_Transactions (fraud_status)
    INCLUDE (amount, date_key, merchant_key, card_key);
GO

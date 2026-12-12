-- ============================================================================
-- Financial Transaction Intelligence Platform
-- File 1: DDL Operations (Database, Gold Schema & Star Schema Tables)
-- Target DBMS: Microsoft SQL Server
-- ============================================================================

-- Create target Data Warehouse database if it does not exist
IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'FinancialDW')
BEGIN
    CREATE DATABASE FinancialDW;
END
GO

USE FinancialDW;
GO

-- Create the gold schema for business-ready Star Schema tables
IF NOT EXISTS (SELECT * FROM sys.schemas WHERE name = 'gold')
BEGIN
    EXEC('CREATE SCHEMA gold');
END
GO

-- ============================================================================
-- 1. Dimension Tables (5 Conformed Dimensions)
-- ============================================================================

-- Customer Dimension: Demographics, financial profile, and geolocation
CREATE TABLE gold.Dim_Customer (
    customer_key INT IDENTITY(1,1) PRIMARY KEY, -- Surrogate Key
    client_id INT NOT NULL UNIQUE,              -- Natural Key from users_data.csv
    current_age TINYINT NOT NULL,
    age_group VARCHAR(20) NOT NULL,             -- Derived in ETL (18-25, 26-35, 36-50, 51-65, 65+)
    gender VARCHAR(10) NOT NULL,
    yearly_income DECIMAL(12, 2) NOT NULL,      -- Cleaned from '$' currency text
    per_capita_income DECIMAL(12, 2) NOT NULL,  -- Cleaned from '$' currency text
    total_debt DECIMAL(12, 2) NOT NULL,         -- Cleaned from '$' currency text
    credit_score SMALLINT NOT NULL,
    num_credit_cards TINYINT NOT NULL,
    latitude DECIMAL(9, 6) NOT NULL,
    longitude DECIMAL(9, 6) NOT NULL
);

-- Card Dimension: Payment card attributes (sensitive PII excluded)
CREATE TABLE gold.Dim_Card (
    card_key INT IDENTITY(1,1) PRIMARY KEY,     -- Surrogate Key
    card_id INT NOT NULL UNIQUE,                -- Natural Key from cards_data.csv
    card_brand VARCHAR(30) NOT NULL,            -- Visa, Mastercard, Amex, Discover
    card_type VARCHAR(30) NOT NULL,             -- Debit, Credit, Debit (Prepaid)
    has_chip BIT NOT NULL,                      -- 1 = YES, 0 = NO
    credit_limit DECIMAL(12, 2) NOT NULL,       -- Cleaned from '$' currency text
    acct_open_date DATE NOT NULL,               -- Parsed from MM/YYYY
    expires DATE NOT NULL                       -- Parsed from MM/YYYY
);

-- Date Dimension: Full calendar covering 2010-01-01 to 2019-10-31
CREATE TABLE gold.Dim_Date (
    date_key INT PRIMARY KEY,                   -- Smart Key in YYYYMMDD format
    full_date DATE NOT NULL,
    [day] TINYINT NOT NULL,
    [month] TINYINT NOT NULL,
    month_name VARCHAR(15) NOT NULL,
    [quarter] TINYINT NOT NULL,
    [year] SMALLINT NOT NULL,
    day_of_week VARCHAR(15) NOT NULL,
    is_weekend BIT NOT NULL                     -- 1 = Saturday/Sunday, 0 = Weekday
);

-- Merchant Dimension: Merchant IDs enriched with MCC category descriptions
CREATE TABLE gold.Dim_Merchant (
    merchant_key INT IDENTITY(1,1) PRIMARY KEY, -- Surrogate Key
    merchant_id INT NOT NULL,                   -- Natural Key
    mcc SMALLINT NOT NULL,                      -- Merchant Category Code (4-digit)
    mcc_description VARCHAR(255) NOT NULL       -- Joined from mcc_codes.json
);

-- Location Dimension: Physical merchant geography and online channel isolation
CREATE TABLE gold.Dim_Location (
    location_key INT IDENTITY(1,1) PRIMARY KEY, -- Surrogate Key
    merchant_city VARCHAR(100) NOT NULL,        -- 'ONLINE' when missing
    merchant_state VARCHAR(50) NOT NULL,        -- 'ONLINE' when missing
    zip VARCHAR(20) NOT NULL,                   -- 'N/A' when missing, stripped of '.0'
    is_online BIT NOT NULL                      -- 1 = Online/Virtual, 0 = Physical
);

-- ============================================================================
-- 2. Central Fact Table (Grain: 1 row per financial transaction)
-- ============================================================================

CREATE TABLE gold.Fact_Transactions (
    transaction_id BIGINT PRIMARY KEY,          -- Source transaction identifier
    customer_key INT NOT NULL,                  -- FK -> gold.Dim_Customer
    card_key INT NOT NULL,                      -- FK -> gold.Dim_Card
    merchant_key INT NOT NULL,                  -- FK -> gold.Dim_Merchant
    location_key INT NOT NULL,                  -- FK -> gold.Dim_Location
    date_key INT NOT NULL,                      -- FK -> gold.Dim_Date
    amount DECIMAL(10, 2) NOT NULL,             -- Measure: Transaction value in USD
    transaction_hour TINYINT NOT NULL,          -- Derived hour of day (0-23)
    use_chip VARCHAR(30) NOT NULL,              -- Swipe / Chip / Online Transaction
    errors VARCHAR(150) NOT NULL,               -- Standardized ('No Error' when null)
    is_refund BIT NOT NULL,                     -- Derived flag: 1 if amount < 0, else 0
    is_fraud TINYINT NULL,                      -- 1 = Fraud, 0 = Legit, NULL = Unlabeled
    fraud_status VARCHAR(20) NOT NULL,          -- 'Fraud' / 'Legit' / 'Unlabeled'
    CONSTRAINT FK_Fact_Customer FOREIGN KEY (customer_key) REFERENCES gold.Dim_Customer(customer_key),
    CONSTRAINT FK_Fact_Card     FOREIGN KEY (card_key)     REFERENCES gold.Dim_Card(card_key),
    CONSTRAINT FK_Fact_Merchant FOREIGN KEY (merchant_key) REFERENCES gold.Dim_Merchant(merchant_key),
    CONSTRAINT FK_Fact_Location FOREIGN KEY (location_key) REFERENCES gold.Dim_Location(location_key),
    CONSTRAINT FK_Fact_Date     FOREIGN KEY (date_key)     REFERENCES gold.Dim_Date(date_key)
);
GO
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

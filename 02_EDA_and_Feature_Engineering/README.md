# Stage 4: Exploratory Data Analysis (EDA) & Feature Engineering

## Quick Start for Teammates
1. Make sure `FinancialDW` is restored in SQL Server (`Data_Engineering_Package/03_Database_and_Schema/README_Restore_FinancialDW.md`).
2. Install Python dependencies from the repo root:
   ```bash
   pip install -r requirements.txt
   ```
3. Run `sql_connector_starter.py` to test your SQL Server connection and pull the Customer Analytics Mart (1,219 active-customer rows).

## Key Findings to Remember from Stage 1–3
- **Time Span:** `2010-01-01` to `2019-10-31` (2019 has 10 months only).
- **Refunds:** `660,049` negative transactions (`is_refund = 1`, 4.96%).
- **Fraud Labels:** `13,332` Fraud (`1`), `8,901,631` Legit (`0`), and `4,390,952` Unlabeled (`NULL`).
- **Online Fraud:** `65.8%` of fraud occurs in `ONLINE` transactions; `Italy` (65.04%) and `Haiti` (95.83%) show extreme fraud rates.

# Stage 5: Data Mining (Customer Segmentation & Fraud Classification)

Add your Data Mining notebooks/scripts here.

## Important Modeling Guidelines
- **Fraud Classification:** Only use rows where `is_fraud IS NOT NULL` (`8,914,963` labeled rows).
- **Extreme Class Imbalance:** Fraud is `0.15%` (`13,332` positive cases). Evaluate models using **Precision, Recall, F1-Score, and PR-AUC** (not Accuracy alone).
- **Zero Data Leakage:** Perform train/test splits (ideally temporal or stratified) **before** scaling, resampling (SMOTE/undersampling), or target encoding.
- **Customer Clustering:** Use `Dim_Customer` + aggregated RFM/spending features (`sql_connector_starter.py` provides a starting query).
- **Drop Zero-Variance Features:** `card_on_dark_web` was already excluded because 100% of cards are `'No'`.

# Stage 5: Data Mining & Machine Learning

This folder contains the **end-to-end Data Mining pipeline** for the **Financial Transaction Intelligence Platform (FTIP)** built on **`FinancialDW.gold`** (`13,305,915` transactions, `2,000` cardholders, `8,914,963` labeled rows).

It solves two core mining tasks plus statistical validation and explainability enhancements:
1. **Unsupervised Customer Segmentation (`src/kmeans_segments.py`):** Behavioral clustering (`K-Means`, `k = 4`) across the `1,219` active cardholders, paired with separate tracking of the `781` inactive cardholders (`2,000` total in `Dim_Customer`).
2. **Supervised Fraud Detection (`src/final_fix_analysis.py`):** Temporal out-of-time classification (`HistGradientBoosting` + 2018-only `IsotonicRegression` calibration) trained on strictly leak-free features (**PR-AUC `0.684`**, **Precision `80.4%`**, **Recall `65.4%`**, **Recall@2K `87.6%`**, **Brier `0.00064`**).

---

## Folder Structure

```text
03_Data_Mining/
├── README.md                              # You are here — architecture, methodology, metrics & guide
├── BIDM_Model_Card.md                     # Model governance card for fraud_model_final.joblib
├── requirements.txt                       # Python dependencies (minimum compatible versions)
├── run_all.ps1                            # One-command full Stage 5 pipeline execution (PowerShell)
├── sql/                                   # SQL extraction queries against FinancialDW.gold
│   ├── 02_customer_mart.sql               # Customer-level behavioral mart (1,219 active rows)
│   └── 03_fraud_extract.sql               # Labeled transaction extract (8,914,963 rows)
├── src/                                   # Core Data Mining & ML pipeline scripts
│   ├── extract_data.py                    # SQL Server -> Parquet exporter (data/*.parquet)
│   ├── kmeans_segments.py                 # K-Means segmentation (k=2..8, k=4) + complete 2,000-user export
│   ├── final_fix_analysis.py              # FINAL no-snapshot HistGB + Isotonic calibration + ablation
│   ├── gap_fix_analysis.py                # Feature/model ablations, threshold cost table & K-Means stability
│   ├── behavioral_fraud_model.py          # Strictly-prior history features + Random Forest one-hot comparison
│   ├── insights_analysis.py               # Labeled fraud breakdowns, PR curve & final-model permutation importance
│   ├── enhancement_analysis.py            # Italy-excluded audit, statistical tests, GMM/RFM, Beta-Binomial, rules
│   └── predict_demo.py                    # CLI live scoring demo on sample transactions
├── tests/
│   └── test_feature_logic.py              # Fast offline unit & artifact integrity tests
├── outputs/
│   ├── fraud_model_final.joblib           # Delivered HistGradientBoosting + Isotonic bundle
│   ├── customer_segments.csv              # K-Means assignments for 1,219 active customers
│   ├── customer_segments_complete_2000.csv# Complete 2,000-customer mapping (active clusters + 781 inactive)
│   ├── segment_profile.csv                # Behavioral centroid summary per cluster
│   ├── k_selection.csv                    # Inertia & Silhouette for k = 2..8
│   ├── final_fixes/                       # Delivered model metrics, calibration & feature list
│   ├── gap_fixes/                         # Ablation results, threshold cost table, error analysis & ARI stability
│   ├── insights/                          # Labeled EDA summaries, permutation importance & segment fraud link
│   └── enhancements/                      # Statistical tests, GMM/RFM comparison, Beta-Binomial & rules
└── reports/
    ├── BIDM_Fraud_Detection_Report.md / .pdf
    ├── BIDM_Customer_Segmentation_Insights_Report.md / .pdf
    ├── BIDM_Enhancements_Appendix.md
    └── charts/                            # Canonical report visualizations (.png)
```

> **Note:** Raw/extracted `data/*.parquet` files (`~400+ MB`) are ignored by `.gitignore` and generated locally via `src/extract_data.py`.

---

## Core Results Summary

### 1. Customer Segmentation (`K-Means, k = 4`)
- **Scope:** `1,219` active cardholders (`781` / `39.1%` of the `2,000` cardholders have `0` transactions and are tagged separately as `Inactive - no transactions`).
- **Features (`12`, log1p-skewed + standardized):** `txn_count`, `total_spend`, `avg_amount`, `online_share`, `chip_share`, `night_share`, `error_rate`, `refund_rate`, `distinct_mcc_count`, `distinct_merchant_count`, `cards_used`, `recency_days`.
- **Stability (`k = 4`):** Silhouette `0.171` (beats GMM `0.115` and RFM `-0.014` at `k = 4`; chosen from actionable window `k = 3..6`); Seed ARI `0.77` mean, 80% Bootstrap ARI `0.68` mean.

| Cluster | Segment Name | Customers | Avg Txns | Avg Spend (`$`) | Online Share | Key Profile |
|---:|---|---:|---:|---:|---:|---|
| `0` | Dormant formerly active | `14` | `5,976` | `\$293,252` | `10.3%` | Mean recency `~1,214` days; small legacy cohort |
| `1` | Core active high-spend | `713` | `11,798` | `\$617,592` | `6.6%` | Highest credit scores & card counts; card-present heavy |
| `2` | Moderate chip-leaning | `353` | `7,181` | `\$264,767` | `7.8%` | Lowest average income (`~$34.3K`); highest 2019 fraud rate (`0.211%`) |
| `3` | Digital-first power users | `139` | `16,370` | `\$729,807` | `37.3%` | Highest volume/spend; lowest 2019 fraud rate (`0.105%`) |
| `inactive` | Inactive - no transactions | `781` | `0` | `\$0` | `—` | Reactivation target (`39.1%` of customer base) |

---

### 2. Fraud Detection (`HistGradientBoosting` — Strict Temporal Protocol)
- **Protocol:** Train on `2010–2017` (all fraud + `600,000` sampled legit, `class_weight='balanced'`) → Tune F1 threshold & fit `IsotonicRegression` on `2018` → Test once on `2019` at real `0.175%` prevalence (`777,339` rows, `1,360` fraud).
- **Leakage Removal:** Removed `7` current-customer snapshot attributes (`current_age`, `yearly_income`, `total_debt`, `credit_score`, `num_credit_cards`, `age_group`, `amount_to_income`), leaving **`14` clean transaction/card/merchant features**.
- **Delivered Metrics (`after_no_snapshot_FINAL`):**
  - **PR-AUC:** `0.6844` | **ROC-AUC:** `0.9989`
  - **Precision / Recall / F1 (@ threshold `0.9875`):** `80.40%` / `65.44%` / `72.15%` (`TP = 890`, `FP = 217`, `FN = 470`)
  - **Alert Budget Recall:** `60.2%` @ Top 1,000 alerts | `87.6%` @ Top 2,000 alerts
  - **Isotonic Calibration (2018-fitted):** Brier score improves from `0.02784` (raw) to **`0.00064`** (calibrated mean `0.178%` vs actual `0.175%`).
- **Critical Audit Finding (Synthetic Signal):** All `1,360` fraud cases in `2019` originate in `merchant_state = 'Italy'` (`4,706` historical rows at `65.0%` fraud across the dataset — a documented artifact of IBM's synthetic TabFormer generator). Separating `ONLINE` encoding preserves `0.678` PR-AUC, while removing `merchant_state` drops PR-AUC to `0.0114` (`0.0316` when adding strictly-prior customer velocity features).

---

## How to Run & Test

### Quick Offline Verification (No SQL Server Needed)
```powershell
cd 03_Data_Mining
python tests\test_feature_logic.py
python src\predict_demo.py
```

### Full End-to-End Rebuild From `FinancialDW`
Ensure **`FinancialDW`** is restored in SQL Server (`.\SQLEXPRESS` by default; override via `$env:BIDM_SQL_SERVER`):
```powershell
cd 03_Data_Mining
.\run_all.ps1
```
*(Pass `-IncludeEDA` to also re-execute Stage 4 `eda_statistics.py` and the Jupyter notebook).*

---

## Downstream Integration
- **Stage 6 Dashboard (`../04_Dashboards/app.py`):** Page `03 | Customers & Segments` consumes `outputs/customer_segments_complete_2000.csv`, and Page `05 | ML Models & Decision Lab` consumes `fraud_model_final.joblib`, `metrics.json`, `permutation_importance.csv`, `threshold_cost_table.csv`, and `association_rules_fraud.csv`.
- **Detailed Reports:** See [`BIDM_Model_Card.md`](BIDM_Model_Card.md), [`reports/BIDM_Fraud_Detection_Report.md`](reports/BIDM_Fraud_Detection_Report.md), [`reports/BIDM_Customer_Segmentation_Insights_Report.md`](reports/BIDM_Customer_Segmentation_Insights_Report.md), and [`reports/BIDM_Enhancements_Appendix.md`](reports/BIDM_Enhancements_Appendix.md).

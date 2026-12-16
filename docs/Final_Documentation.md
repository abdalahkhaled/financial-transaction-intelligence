# Financial Transaction Intelligence Platform (FTIP)
## Final Capstone Project Documentation (End-to-End Business Intelligence & Data Mining)

**Project Domain:** Retail Banking, Payment Card Analytics & Financial Risk Intelligence  
**Scale:** `13,305,915` Transactions (`2010-01-01` to `2019-10-31`) · `\$571.84M` Net Volume · `2,000` Cardholders · `6,146` Cards · `109` Merchant Categories · `8,914,963` Labeled Fraud Records  
**Live Deployments:** [Streamlit Interactive App](https://financial-transaction-intelligence-brhdzxz38gzmobpexdo6qb.streamlit.app/) · [Power BI Dashboard](https://app.powerbi.com/view?r=eyJrIjoiY2Y0MTVjYzQtNWQ5ZS00NjAwLTk4NWItNTY0YWVmM2QxMDYwIiwidCI6ImVhZjYyNGM4LWEwYzQtNDE5NS04N2QyLTQ0M2U1ZDc1MTZjZCIsImMiOjh9) · [Google Drive Deliverables (`.pbix` & `.bak`)](https://drive.google.com/drive/folders/1_dLo3-LjtM6DREf_w8OVtJhlzuxJtZFw)

---

## Table of Contents

1. [Executive Summary & Headline Outcomes](#1-executive-summary--headline-outcomes)
2. [Business Problem, Stakeholders & Analytical Objectives](#2-business-problem-stakeholders--analytical-objectives)
3. [Dataset Selection & Empirical Audit](#3-dataset-selection--empirical-audit)
4. [Data Architecture, ETL Pipeline & Warehouse Design (Stages 1–2)](#4-data-architecture-etl-pipeline--warehouse-design-stages-12)
5. [OLAP Server Architecture & Verified Operations (Stage 3)](#5-olap-server-architecture--verified-operations-stage-3)
6. [Exploratory Data Analysis & Feature Engineering (Stage 4)](#6-exploratory-data-analysis--feature-engineering-stage-4)
7. [Data Mining & Machine Learning (Stage 5)](#7-data-mining--machine-learning-stage-5)
   - [7.1 Customer Behavioral Segmentation (`K-Means, k = 4`)](#71-customer-behavioral-segmentation-k-means-k--4)
   - [7.2 Supervised Fraud Detection (`HistGradientBoosting`)](#72-supervised-fraud-detection-histgradientboosting)
   - [7.3 Ablation Audits, Explainability & Threshold Economics](#73-ablation-audits-explainability--threshold-economics)
8. [Interactive Business Intelligence & ML Dashboards (Stage 6)](#8-interactive-business-intelligence--ml-dashboards-stage-6)
9. [Limitations, Risks & Model Governance](#9-limitations-risks--model-governance)
10. [Strategic Business Recommendations & Action Roadmap](#10-strategic-business-recommendations--action-roadmap)
11. [Appendix: Deliverables Map & Live Project Links](#11-appendix-deliverables-map--live-project-links)

---

## 1. Executive Summary & Headline Outcomes

The **Financial Transaction Intelligence Platform (FTIP)** unifies raw multi-source payment card logs into a production-grade SQL Server Data Warehouse, statistical audit layer, machine learning decision engine, and dual interactive BI dashboards.

| Pillar | Key Accomplishment | Headline Metric / Verified Outcome |
|---|---|---|
| **Data Warehouse (`FinancialDW.gold`)** | Medallion ETL (`Bronze → Silver → Gold`) into a Pure Star Schema | **13,305,915** fact rows, **5** conformed dimensions, **0** orphan keys, **6** covering indexes (`~3.6 GB`) |
| **ROLAP Analytics** | Specialized SQL (`ROLLUP`, `PIVOT`) executed directly on Star Schema | Verified `Slice`, `Dice`, `Roll-Up`, `Drill-Down`, `PIVOT` across 10 years (`\$571.84M` net volume) |
| **Statistical EDA** | Exact population hypothesis tests across `8.91M` labeled rows | Online drives **65.85%** of fraud (`0.841%`); fraud ticket **2.57×** legit (`\$110.23` vs `\$42.85`) |
| **Customer Segmentation** | Behavioral `K-Means (k = 4)` + separate dormant cohort isolation | **1,219** active cardholders segmented (`Silhouette 0.171`) + **781** (`39.05%`) inactive isolated |
| **Fraud Detection ML** | Leak-free `HistGradientBoosting` + 2018 `IsotonicRegression` calibration | Out-of-time 2019 **PR-AUC `0.684`**, **ROC-AUC `0.999`**, **Precision `80.4%`**, **Recall@2K `87.6%`**, **Brier `0.00064`** |
| **BI & Decision Delivery** | Dual-mode Streamlit Web App + Interactive Power BI Report | **5** Streamlit pages (`7.94 MB` Parquet cloud cache) + live `fraud_model_final.joblib` scorer |

---

## 2. Business Problem, Stakeholders & Analytical Objectives

### Core Business Problem
> *How can a retail financial institution integrate cardholder profiles, payment card portfolios, merchant categories, geographic locations, and high-volume transaction streams to detect fraudulent activity early, uncover actionable customer segments, monitor channel/merchant risk, and empower operations and executive teams with real-time decision support?*

### Target Stakeholders & Analytical KPIs

| Stakeholder Group | Core Business Need | Key Deliverables & KPIs |
|---|---|---|
| **Fraud Risk & Security Operations** | Flag high-risk transactions early without flooding analysts with false alerts | Fraud Rate (`%`), Alerts per 10k Tx, Precision/Recall Trade-Off, Channel & Geo Risk Heatmaps |
| **Retail Banking & Card Product Team** | Track brand adoption (`Visa`, `Mastercard`, `Amex`, `Discover`) & EMV chip migration | Volume & Spend by Brand/Type, Chip vs Swipe vs Online Migration, Decline/Error Rates |
| **Customer Analytics & CRM** | Segment cardholders by actual spend/channel habits and target dormant accounts | 4 Behavioral Segments + 781 Inactive Reactivation List, Credit Utilization, Avg Ticket |
| **Executive Leadership** | Monitor portfolio growth, refund drag, and strategic risk exposure | Net vs Gross Spend (`\$571.84M` vs `\$639.35M`), YoY Growth, Fraud Loss Exposure (`\$1.47M`) |

---

## 3. Dataset Selection & Empirical Audit

Five raw source files from the Kaggle *Financial Transactions Dataset* were profiled and verified to share **100% referential integrity** (`0` missing `client_id`, `card_id`, or `mcc` keys):

| Source File | Format / Size | Row Count | Verified Quality Findings & Cleaning Rules |
|---|---|---:|---|
| `transactions_data.csv` | CSV (`1.20 GB`) | `13,305,915` | `2010-01-01` to `2019-10-31`; `$` currency strings; `660,049` refunds (`4.96%`); `1.56M` null states & `1.65M` null zips -> standardized to `ONLINE` / `N/A`; `98.4%` null errors -> `'No Error'` |
| `users_data.csv` | CSV (`0.16 MB`) | `2,000` | `0` nulls, `0` duplicates; ages `18–101`; credit scores `480–850`; `$` income/debt strings parsed to `DECIMAL(12,2)` |
| `cards_data.csv` | CSV (`0.49 MB`) | `6,146` | `0` nulls; 4 brands, 3 card types; PII (`card_number`, `cvv`) stripped; constant `card_on_dark_web = 'No'` dropped |
| `mcc_codes.json` | JSON (`4.6 KB`) | `109` | Clean 4-digit Merchant Category Code lookup dictionary |
| `train_fraud_labels.json` | JSON (`151.7 MB`) | `8,914,963` | Consistent `~67.0%` coverage/year: **`13,332` Fraud (`0.15%`)**, `8,901,631` Legit, `4,390,952` Unlabeled (`NULL`) |

---

## 4. Data Architecture, ETL Pipeline & Warehouse Design (Stages 1–2)

### Medallion Flow & Pure Star Schema (`FinancialDW.gold`)
We implemented a **Medallion Flow (`Bronze → Silver → Gold`)** feeding a **Pure Star Schema** inside Microsoft SQL Server Express (`FinancialDW`). Bronze extraction and Silver standardization run in chunked Python memory (`500k–1M` row batches via `full_etl_pipeline.py` with `fast_executemany=True`) rather than duplicating three 13.3M-row tables on disk, keeping total database footprint at **`~3.6 GB`** (well below SQL Server Express's `10 GB` limit).

| Table (`gold`) | Grain & Role | Keys & Key Attributes |
|---|---|---|
| `gold.Fact_Transactions` | Central Fact (`13,305,915` rows; 1 row/tx) | PK: `transaction_id`; 5 FKs; `amount`, `transaction_hour`, `use_chip`, `errors`, `is_refund`, `is_fraud (1/0/NULL)`, `fraud_status` |
| `gold.Dim_Customer` | Customer (`2,000` rows) | `customer_key`, `client_id`, `age_group` (`18-25`..`65+`), `gender`, `yearly_income`, `total_debt`, `credit_score`, `latitude`, `longitude` |
| `gold.Dim_Card` | Card (`6,146` rows) | `card_key`, `card_id`, `card_brand`, `card_type`, `has_chip`, `credit_limit`, `acct_open_date`, `expires` (no PII) |
| `gold.Dim_Date` | Calendar (`3,591` days, `2010–2019`) | `date_key (YYYYMMDD)`, `full_date`, `day`, `month`, `quarter`, `year`, `day_of_week`, `is_weekend` |
| `gold.Dim_Merchant` | Merchant (`MCC`-enriched) | `merchant_key`, `merchant_id`, `mcc`, `mcc_description` |
| `gold.Dim_Location` | Geography (`25,425` rows) | `location_key`, `merchant_city`, `merchant_state`, `zip`, `is_online` |

### Engineering Hardening & Indexing
- **Resolved Pandas `NaN` / `zip` Edge Case:** Float zip strings (`58523.0`) and `StringDtype` `NaN` preservation caused lookup mismatches during early ETL runs; applying `.fillna("N/A")` before `.astype(str)` and regex-stripping `\.0$` achieved **100% location matching** and **0 NULL foreign keys**.
- **6 Covering Non-Clustered Indexes (`02_indexing.sql`):** `IX_Fact_Date`, `IX_Fact_Customer`, `IX_Fact_Card`, `IX_Fact_Merchant`, `IX_Fact_Location`, and `IX_Fact_Fraud` with `INCLUDE (amount, is_fraud, ...)` enable index-only scans for BI and OLAP workloads.

---

## 5. OLAP Server Architecture & Verified Operations (Stage 3)

### Architectural Choice: Why **ROLAP** Over MOLAP/HOLAP?
- **Selected:** **ROLAP (Relational OLAP)** backed by SQL Server Specialized SQL Extensions (`ROLLUP`, `GROUPING`, `PIVOT`) and covering indexes.
- **Justification:** Pre-aggregating 5 high-cardinality dimensions (25,425 locations, 75K+ merchant pairs) across 13.3M rows in MOLAP causes severe *cube explosion* and breaks Express storage limits. ROLAP executes directly on `FinancialDW.gold` with zero cube duplication and native Power BI connectivity.

| OLAP Operation | Business Question Answered | Verified SQL Server Result Summary |
|---|---|---|
| **1. SLICE** | Brand performance in `Year = 2018` | **Mastercard:** `754,077` tx (`\$30.14M`, `827` fraud) · **Visa:** `518,828` tx (`\$22.76M`, `636` fraud) · **Amex:** `\$4.78M` · **Discover:** `\$1.95M` |
| **2. DICE** | Top MCCs for Credit cards in `CA` (`2018–2019`) | **Money Transfer:** `\$646,120` · **Wholesale Clubs:** `\$366,539` · **Groceries:** `\$344,175` · **Drug Stores:** `\$321,506` (`0` fraud in top 5) |
| **3. ROLL-UP** | Quarter → Year → Grand Total (`2017–2018`) | **2017:** `1,399,308` tx (`\$59,628,480.63`) · **2018:** `1,394,792` tx (`\$59,627,317.94`) · **Total:** `2,794,100` tx (`\$119,255,798.57`) |
| **4. DRILL-DOWN** | Top fraud states → `ONLINE` channel split | **ONLINE:** `8,779` fraud (`0.84%`), `100%` via `Online Transaction`; **Italy:** `3,061` fraud (`65.04%`); **Haiti:** `253` fraud (`95.83%`) |
| **5. PIVOT** | Annual spend across 4 Card Brands (`2010–2019`) | Steady growth from 2010 (`Visa \$20.58M / MC \$27.26M`) to 2018 (`Visa \$22.76M / MC \$30.14M`); 2019 reflects Jan–Oct only |

![Verified OLAP Operations Report](../Data_Engineering_Package/04_Architecture_and_Designs/OLAP_Operations_Report.png)

---

## 6. Exploratory Data Analysis & Feature Engineering (Stage 4)

### Portfolio Scale & Transaction Quality
- **Purchases:** `12,645,866` rows (`95.04%`, `\$639,354,564.62`, mean `\$50.56`).
- **Refunds:** `660,049` rows (`4.96%`, `-\$67,519,042.34`, mean `-\$102.29`) — double the ticket size of purchases, isolated via `is_refund = 1` so gross sales are never distorted.
- **Unlabeled Records (`33.0%`):** `4,390,952` rows closely mirror `Legit` spend (`\$43.03` mean vs `\$42.85`) and are strictly excluded from supervised fraud training labels.
- **Right-Skewed Spending:** Across a deterministic sample of `351,480` purchases, Median = **`\$32.71`** vs Mean = **`\$53.14`**, `P95 = \$160.00`, `P99 = \$361.57`, Skewness = `9.18` — proving log-transforms and relative ticket ratios are essential.

### Exact Statistical Hypothesis Tests & Risk Drivers (`8.91M` Labeled Rows)
- **Channel Dominance ($\chi^2 = 38,468.72$, $p < 10^{-300}$, Cramér's $V = 0.0657$):** `Online Transaction` records **`0.8409%` fraud** (`8,779` cases = **`65.85%`** of all fraud) vs `0.0992%` (`Chip`) and `0.0295%` (`Swipe`).
- **Severity Gap (Welch's $t = 36.40$, $p = 1.18 \times 10^{-276}$):** Fraud averages **`\$110.23`** vs **`\$42.85`** for Legit (`\$1.47M` direct labeled fraud loss).
- **Geography & MCC Extremes:** `Italy` records **`65.04%`** (`3,061 / 4,706`), while top risk MCCs (`>= 1,000` tx) are **Computers (`10.83%`)**, **Electronics (`8.57%`)**, **Precious Stones (`6.87%`)**, and **Furniture (`6.54%`)**.
- **Customer Feature Mart:** Created clean active (`1,219` rows) and full (`2,000` rows) behavioral tables in `02_EDA_and_Feature_Engineering/stats_output/`, discovering that **`781` customers (`39.05%`)** have zero transactions.

![Annual Net Volume and Fraud Rate](../02_EDA_and_Feature_Engineering/charts/02_annual_trends_and_fraud_rate.png)

![Payment Channel and Hourly Fraud Rate](../02_EDA_and_Feature_Engineering/charts/03_channel_and_hourly_fraud.png)

---

## 7. Data Mining & Machine Learning (Stage 5)

### 7.1 Customer Behavioral Segmentation (`K-Means, k = 4`)
- **Methodology:** `12` behavioral features (`txn_count`, `total_spend`, `avg_amount`, `online_share`, `chip_share`, `night_share`, `error_rate`, `refund_rate`, `distinct_mcc_count`, `distinct_merchant_count`, `cards_used`, `recency_days`) `log1p`-transformed and standardized across the `1,219` active cardholders. `781` zero-transaction accounts were preserved separately in `customer_segments_complete_2000.csv`.
- **Model Selection & Stability:** Within the actionable range `k = 3..6`, **`k = 4`** achieved the highest Silhouette (**`0.171`**), outperforming **GMM (`0.115`)** and **RFM quartiles (`-0.014`)** at `k = 4`. Stability checks (`Seed ARI = 0.774`, `Bootstrap 80% ARI = 0.676`) confirm core clusters hold while borderline customers overlap smoothly.

| Segment | Segment Name | Customers | Avg Txns | Avg Spend (`$`) | Online Share | Avg Income (`$`) | 2019 Fraud Rate |
|---:|---|---:|---:|---:|---:|---:|---:|
| `0` | **Dormant formerly active** | `14` | `5,976` | `\$293,252` | `10.3%` | `\$46,253` | `0.000%` |
| `1` | **Core active high-spend** | `713` | `11,798` | `\$617,592` | `6.6%` | `\$49,677` | `0.183%` |
| `2` | **Moderate chip-leaning** | `353` | `7,181` | `\$264,767` | `7.8%` | `\$34,301` | **`0.211%`** |
| `3` | **Digital-first power users** | `139` | `16,370` | `\$729,807` | **`37.3%`** | `\$49,089` | **`0.105%`** |
| `inactive` | **Inactive - no transactions** | `781` | `0` | `\$0` | `—` | — | `—` |

![K-Means Silhouette Selection](../03_Data_Mining/charts/kmeans_silhouette.png)

![2019 Fraud Rate by Customer Segment](../03_Data_Mining/charts/fraud_rate_by_segment.png)

### 7.2 Supervised Fraud Detection (`HistGradientBoosting`)
- **Strict Out-of-Time Protocol:** Trained on `2010–2017` (all fraud + `600,000` sampled legit, `class_weight='balanced'`), threshold-tuned & calibrated on `2018`, and tested once on `2019` at real **`0.175%` prevalence** (`777,339` rows, `1,360` fraud).
- **Snapshot Leakage Elimination:** Removed `7` static present-day customer attributes (`current_age`, `yearly_income`, `total_debt`, `credit_score`, `num_credit_cards`, `age_group`, `amount_to_income`), delivering **`fraud_model_final.joblib`** on **`14` clean features**.
- **Isotonic Calibration (2018-fitted):** Reduced 2019 Brier score from `0.02784` (raw) to **`0.00064`** (`mean calibrated = 0.178%` vs `0.175%` actual).

| Model (2019 Real-Prevalence Test) | Precision | Recall | F1 | PR-AUC | ROC-AUC | Alerts / 10k | Recall@2K |
|---|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression (Baseline) | `0.083` | `0.310` | `0.131` | `0.057` | `0.973` | `65.4` | — |
| Random Forest (One-Hot Temporal) | `0.034` | `0.672` | `0.065` | `0.023` | `0.963` | `343.7` | — |
| `HistGradientBoosting` (Retired w/ Snapshot) | `0.807` | `0.668` | `0.731` | `0.729` | `0.9989` | `14.5` | `0.867` |
| **`HistGradientBoosting` (FINAL, 14 Features)** | **`0.804`** | **`0.654`** | **`0.722`** | **`0.684`** | **`0.9989`** | **`14.2`** | **`0.876`** |

![2019 Precision-Recall Curve](../03_Data_Mining/charts/pr_curve_2019.png)

### 7.3 Ablation Audits, Explainability & Threshold Economics
- **Synthetic Signal Audit (`Italy` Pattern):** Permutation importance identifies `merchant_state` (`0.880`) and `mcc_description` (`0.741`) as dominant drivers. Separating `ONLINE` encoding preserves `0.678` PR-AUC, an `Italy`-only indicator retains `0.674`, and removing `merchant_state` drops PR-AUC to `0.0114` (`0.0316` with strictly-prior customer velocity features). **All `1,360` fraud cases in `2019` occur in `Italy`** (consistent with IBM TabFormer synthetic benchmarks). Outside Italy (`775,741` rows), false alerts remain low at `2.36 / 10k` (`183` alerts) at threshold `0.9875`.
- **Supplementary Explainability:** Beta-Binomial shrinkage (`strength = 1,000`) stabilizes noisy low-volume MCCs (*Cruise Lines* `59.8%` raw -> `13.0%` posterior), a depth-3 rule tree (`PR-AUC 0.832`) transparently explains the `Italy` leaf, and Association Rules highlight historical `online & refund` patterns (`Lift 64.4`) shifting geographically in 2019.
- **Operating Threshold Economics (`2019`):**

| Threshold | Precision | Recall | F1 | Alerts / 10k | TP / FP / FN | Illustrative Cost (`FN = 50×`) |
|---:|---:|---:|---:|---:|---|---:|
| `0.95` *(Operating)* | `31.2%` | **`92.8%`** | `0.467` | `52.0` | `1,262 / 2,782 / 98` | **`8,944` (Minimum)** |
| `0.98` | `73.5%` | `82.1%` | **`0.776`** | `19.5` | `1,117 / 402 / 243` | `13,669` |
| `0.9875` *(2018 Frozen)* | **`80.4%`** | `65.4%` | `0.722` | **`14.2`** | `890 / 217 / 470` | `24,607` |

- **Error Asymmetry:** False alerts average **`\$283.56`** while missed fraud averages **`\$48.65`**, demonstrating why review rules must combine risk score, channel, and merchant context rather than dollar size alone.

---

## 8. Interactive Business Intelligence & ML Dashboards (Stage 6)

### A. Streamlit + Plotly BI & ML Decision App
- **Live URL:** [Open Streamlit Dashboard](https://financial-transaction-intelligence-brhdzxz38gzmobpexdo6qb.streamlit.app/)
- **Dual-Mode Architecture (`04_Dashboards/app.py`):** Runs on **Live SQL Server (`FinancialDW.gold`)** on Windows and automatically switches to **Cloud Snapshot Mode** (`13` pre-aggregated Zstd Parquet/JSON snapshots totaling **`7.94 MB`** via `build_cache.py`) on Streamlit Community Cloud.
- **5 Analytical Pages (with Dark/Light Theme & Global Slicers):**
  1. `01 | Executive Overview`: Volume, Avg Ticket, Fraud/Refund KPIs, Monthly Dual-Axis Trend, Card Share, Channel Migration, Gross-to-Net Waterfall.
  2. `02 | Fraud & Risk Intelligence`: Channel × Card Fraud Matrix, Top Risk MCCs, Day × Hour Risk Heatmap, Decline Reasons, Top-20 High-Severity Fraud Audit Log.
  3. `03 | Customers & Segments`: Income vs Spend colored by K-Means Segment (`N = 2,000`), Credit Score Boxplot, Age Channel Adoption, EMV Chip Coverage.
  4. `04 | Geo & Merchant Footprint`: US State Choropleth, Cardholder Geo-Scatter, Top 20 MCC Treemap, Top 15 Physical Cities.
  5. `05 | ML Models & Decision Lab`: 2019 Test KPIs, Top 12 Permutation Importance, Leakage Ablation Comparison, Interactive Threshold Simulator, Association Rules, and **Real-Time Transaction Risk Scorer** (`fraud_model_final.joblib`).

### B. Power BI Executive Dashboard
- **Live Interactive Link:** [Open Power BI Dashboard](https://app.powerbi.com/view?r=eyJrIjoiY2Y0MTVjYzQtNWQ5ZS00NjAwLTk4NWItNTY0YWVmM2QxMDYwIiwidCI6ImVhZjYyNGM4LWEwYzQtNDE5NS04N2QyLTQ0M2U1ZDc1MTZjZCIsImMiOjh9)
- **Source `.pbix` + `FinancialDW.bak`:** [Google Drive Deliverables Folder](https://drive.google.com/drive/folders/1_dLo3-LjtM6DREf_w8OVtJhlzuxJtZFw)
- Connects directly to `FinancialDW.gold` Pure Star Schema with DAX KPI measures and executive drill-throughs.

---

## 9. Limitations, Risks & Model Governance

1. **Synthetic Generator Footprint (`Italy` Signal):** Because `2019` labeled fraud concentrates in `Italy` (`65.04%` historical rate), the delivered `0.684` PR-AUC must be treated as a benchmark on synthetic TabFormer data. Before live banking production, retrain on real transaction feeds and validate out-of-geography recall.
2. **Hour-Only Timestamp Granularity:** `Fact_Transactions` stores `transaction_hour` (`0–23`) without minute/second resolution or device/IP telemetry, limiting burst-velocity fraud rules.
3. **Static 10-Year Segmentation Window:** K-Means aggregates full 2010–2019 activity; production CRM pipelines should refresh behavioral segments on a rolling 6–12 month window.
4. **Partial 2019 Calendar:** Source logs stop at `2019-10-31` (10 months); YoY comparisons for 2019 must be interpreted as Jan–Oct YTD.

---

## 10. Strategic Business Recommendations & Action Roadmap

| Horizon | Strategic Initiative | Target Owner | Actionable Implementation | Measurable Business KPI |
|---|---|---|---|---|
| **Immediate (0–3 Months)** | **1. Tiered Risk-Based Fraud Routing** | Fraud Ops & Risk Eng | Deploy `fraud_model_final.joblib` with two cutoffs: **$\ge 0.98$** (`80.4%` precision) -> hold & analyst review; **`0.95–0.98`** -> automated 3DS / SMS step-up OTP | Capture up to **`92.8%`** of fraud while holding manual review queue near `14–20` alerts/10k |
| **Immediate (0–3 Months)** | **2. Online & High-Risk MCC Guardrails** | Card Product & Security | Enforce mandatory step-up authentication on `Online Transaction` (`65.85%` of fraud) and high-risk MCCs (`5045`, `5732`, `5094`), plus close monitoring of **Segment 2 (`0.211%` 2019 fraud)** | Reduce online fraud rate (`0.841%`) and protect low-fraud high-value **Segment 3 (`\$729.8K` avg spend)** |
| **Medium-Term (3–6 Months)** | **3. Dormant Cardholder Reactivation (`781` Accounts)** | CRM & Growth Marketing | Target the **`39.05%` inactive cohort** (`781` cardholders with `0` transactions) via zero-fee first-purchase incentives and mobile wallet onboarding | Lift active cardholder ratio from **`60.95%` to `>75%`** without eroding credit quality |
| **Medium-Term (3–6 Months)** | **4. Data Telemetry & Rolling Segment Refresh** | Data Engineering | Capture **minute/second timestamps**, **device/IP fingerprints**, and **session IDs** in `Fact_Transactions`; switch K-Means to a **quarterly rolling 12-month** window | Enable sub-minute velocity ML features (`>0.032` no-geo PR-AUC lift) and track segment migration |
| **Long-Term (6–12 Months)** | **5. Live-Portfolio Retraining & Drift MLOps** | Data Science & Governance | Retrain supervised models on verified real-world chargebacks (removing synthetic `Italy` bias), monitor weekly alerts/10k, calibrated Brier (`0.00064` baseline), and precision on reviewed alerts | Sustain calibrated risk probability accuracy and prevent silent concept drift across markets |

---

## 11. Appendix: Deliverables Map & Live Project Links

- **GitHub Repository:** `https://github.com/abdalahkhaled/financial-transaction-intelligence`
- **Live Streamlit Dashboard:** `https://financial-transaction-intelligence-brhdzxz38gzmobpexdo6qb.streamlit.app/`
- **Live Power BI Dashboard:** `https://app.powerbi.com/view?r=eyJrIjoiY2Y0MTVjYzQtNWQ5ZS00NjAwLTk4NWItNTY0YWVmM2QxMDYwIiwidCI6ImVhZjYyNGM4LWEwYzQtNDE5NS04N2QyLTQ0M2U1ZDc1MTZjZCIsImMiOjh9`
- **Google Drive Deliverables (`.pbix` & `FinancialDW.bak`):** `https://drive.google.com/drive/folders/1_dLo3-LjtM6DREf_w8OVtJhlzuxJtZFw`
- **Key Technical Modules:**
  - Stages 1–3: `Data_Engineering_Package/` (`full_etl_pipeline.py`, `01_ddl_schema.sql`, `02_indexing.sql`, `03_olap_operations.sql`, Architecture diagrams)
  - Stage 4: `02_EDA_and_Feature_Engineering/` (`eda_statistics.py`, `EDA_and_Feature_Engineering.ipynb`, 12 CSVs, 5 PNGs)
  - Stage 5: `03_Data_Mining/` (`kmeans_segments.py`, `final_fix_analysis.py`, `gap_fix_analysis.py`, `behavioral_fraud_model.py`, `insights_analysis.py`, `enhancement_analysis.py`, `fraud_model_final.joblib`, `BIDM_Model_Card.md`)
  - Stage 6: `04_Dashboards/` (`app.py`, `build_cache.py`, `cache/` 7.94 MB Parquet snapshots)

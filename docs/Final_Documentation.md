# Financial Transaction Intelligence Platform (FTIP)
## Final Capstone Project Documentation (End-to-End Business Intelligence & Data Mining)

> **Publication-Grade PDF Monograph:** [docs/Final_Documentation.pdf](./Final_Documentation.pdf) (16 pages, formatted in the official FTIP brand palette)

| Institution & Course Metadata | Details |
|---|---|
| **University & Faculty** | Alexandria University — Faculty of Business |
| **Department & Level** | Department of Management Information Systems (MIS) — Fourth Year |
| **Course Title** | Business Intelligence & Data Mining (BIDM) Capstone Monograph |
| **Academic Supervision** | **Prof. Ghada El-Khayat** — Professor of Business Intelligence & Data Mining, MIS Department |
| **Practical Section Guidance** | **Ms. Rodina Elfeky** — BIDM Technical Sections & Lab Review (Academic Year 2025 / 2026) |
| **Portfolio Scale** | `13,305,915` Transactions (`2010-01-01` to `2019-10-31`) · `\$571.84M` Net Volume · `2,000` Cardholders · `6,146` Cards · `109` MCCs |
| **ML & BI Benchmark** | `0.684` PR-AUC · `0.9989` ROC-AUC · `87.6%` Recall@2K · `0.00064` Brier Score (Leak-Free 2019 Test) |

**Live Deployments & Deliverables:**
[Streamlit Interactive App](https://financial-transaction-intelligence-brhdzxz38gzmobpexdo6qb.streamlit.app/) · [Power BI Live Dashboard](https://app.powerbi.com/view?r=eyJrIjoiY2Y0MTVjYzQtNWQ5ZS00NjAwLTk4NWItNTY0YWVmM2QxMDYwIiwidCI6ImVhZjYyNGM4LWEwYzQtNDE5NS04N2QyLTQ0M2U1ZDc1MTZjZCIsImMiOjh9) · [Google Drive Deliverables (`.pbix` & `FinancialDW.bak`)](https://drive.google.com/drive/folders/1_dLo3-LjtM6DREf_w8OVtJhlzuxJtZFw) · [GitHub Repository](https://github.com/abdalahkhaled/financial-transaction-intelligence)

### Project Team Roster (11 Members — 4th Year MIS)

| # | Team Member Name | Seat Number | # | Team Member Name | Seat Number |
|---:|---|---:|---:|---|---:|
| `01` | Omar Ahmed | `29661` | `07` | Mariam Tarek | `57926` |
| `02` | Mohamed hamdy | `29677` | `08` | Omar Soliman | `57943` |
| `03` | Abdelrahman Mahmoud | `29655` | `09` | Abdelrahman Fawzy | `29654` |
| `04` | Abdallah Khaled | `57834` | `10` | Mohamed Alaa | `57932` |
| `05` | Omar Ayman | `57962` | `11` | Mahmoud Mohamed | `29684` |
| `06` | Anas Alaa | `57845` | | **Verified Cohort** | **11 Members** |

---

## Table of Contents

1. [Dataset Source & Empirical Audit](#1-dataset-source--empirical-audit) *(PDF p. 3)*
   - [1.1 Multi-Source Kaggle Financial Transactions Inventory](#11-multi-source-kaggle-financial-transactions-inventory) *(PDF p. 3)*
   - [1.2 Empirical Data Quality Findings & Remediation Mapping](#12-empirical-data-quality-findings--remediation-mapping) *(PDF p. 3)*
   - [1.3 Ten-Year Transaction Volume & Labeled Coverage Audit (2010–2019)](#13-ten-year-transaction-volume--labeled-coverage-audit-20102019) *(PDF p. 4)*
2. [Business Problem, Stakeholders & KPIs](#2-business-problem-stakeholders--kpis) *(PDF p. 5)*
   - [2.1 Real Market Problem & Portfolio Baseline](#21-real-market-problem--portfolio-baseline) *(PDF p. 5)*
   - [2.2 Target Stakeholders, Analytical Objectives & KPIs](#22-target-stakeholders-analytical-objectives--kpis) *(PDF p. 5)*
3. [Data Engineering: ETL, Data Warehouse, Star Schema & OLAP](#3-data-engineering-etl-data-warehouse-star-schema--olap) *(PDF p. 6)*
   - [3.1 Hybrid Medallion Architecture (Bronze → Silver → Gold)](#31-hybrid-medallion-architecture-bronze--silver--gold) *(PDF p. 6)*
   - [3.2 Chunked Python ETL Pipeline & Engineered Quality Fixes](#32-chunked-python-etl-pipeline--engineered-quality-fixes) *(PDF p. 6)*
   - [3.3 Pure Star Schema Design, Data Dictionary & Covering Indexes](#33-pure-star-schema-design-data-dictionary--covering-indexes) *(PDF p. 7)*
   - [3.4 OLAP Server Architecture & Verified Operations](#34-olap-server-architecture--verified-operations) *(PDF p. 7)*
4. [Data Science: EDA, Statistical Profiling & Data Mining](#4-data-science-eda-statistical-profiling--data-mining) *(PDF p. 9)*
   - [4.1 Exploratory Data Analysis & Exact Hypothesis Testing](#41-exploratory-data-analysis--exact-hypothesis-testing) *(PDF p. 9)*
   - [4.2 Unsupervised Customer Behavioral Segmentation (K-Means, k = 4)](#42-unsupervised-customer-behavioral-segmentation-k-means-k--4) *(PDF p. 10)*
   - [4.3 Supervised Fraud Detection (Leak-Free HistGradientBoosting)](#43-supervised-fraud-detection-leak-free-histgradientboosting) *(PDF p. 11)*
   - [4.4 Ablation Audits, Explainability, Association Rules & Economics](#44-ablation-audits-explainability-association-rules--economics) *(PDF p. 11)*
5. [Business Intelligence & Interactive Analytics](#5-business-intelligence--interactive-analytics) *(PDF p. 13)*
   - [5.1 Enterprise Power BI Dashboard Suite (Direct Star Schema Model)](#51-enterprise-power-bi-dashboard-suite-direct-star-schema-model) *(PDF p. 13)*
   - [5.2 Streamlit + Plotly Dual-Mode BI & ML Decision Platform](#52-streamlit--plotly-dual-mode-bi--ml-decision-platform) *(PDF p. 13)*
6. [Strategic Business Recommendations & Roadmap](#6-strategic-business-recommendations--roadmap) *(PDF p. 15)*
7. [Conclusion, Limitations & Deliverables Map](#7-conclusion-limitations--deliverables-map) *(PDF p. 16)*

---

## 1. Dataset Source & Empirical Audit

### 1.1 Multi-Source Kaggle Financial Transactions Inventory

The project builds upon the public **Financial Transactions Dataset** (Kaggle benchmark suite derived from IBM TabFormer multi-card simulation logs), spanning nearly ten years from `2010-01-01` through `2019-10-31` across **`1.35 GB`** of raw CSV and JSON sources. Every source file was audited programmatically for schema consistency, key referential integrity, null density, and type anomalies prior to warehouse construction.

| Source File | Format / Size | Record Count | Warehouse Role | Key Profiled Distributions & Schema Highlights |
|---|---|---:|---|---|
| `transactions_data.csv` | CSV (`1.20 GB`) | `13,305,915` | Central Fact Table (`Fact_Transactions`) | `use_chip`: Swipe `6.97M`, Chip `4.78M`, Online `1.56M`; `amount` ranges `-\$500.00` to `\$6,820.20` (incl. `10,639` zero-value auth checks). |
| `users_data.csv` | CSV (`0.16 MB`) | `2,000` | `Dim_Customer` (14 raw cols) | `0` missing values, `0` duplicates; age `18–101`; gender `1,016` Female / `984` Male; `credit_score` `480–850`; full lat/long coordinates. |
| `cards_data.csv` | CSV (`0.49 MB`) | `6,146` | `Dim_Card` (13 raw cols) | `0` missing values; types: Debit (`3,511`), Credit (`2,057`), Debit Prepaid (`578`); EMV chip: `5,500` Yes / `646` No; Visa, MC, Amex, Discover. |
| `mcc_codes.json` | JSON (`4.6 KB`) | `109` | `Dim_Merchant` lookup | Clean 4-digit Merchant Category Code dictionary (e.g., `5411: Grocery Stores`, `5732: Electronics Stores`, `4829: Money Transfer`). |
| `train_fraud_labels.json` | JSON (`151.71 MB`) | `8,914,963` | Target Labels on Fact | Covers `~67.0%` of transactions consistently every year: **`13,332` Fraud (`0.15%`)**, `8,901,631` Legit, and `4,390,952` Unlabeled (`NULL`). |

### 1.2 Empirical Data Quality Findings & Remediation Mapping

Referential cross-checks confirmed **zero orphaned keys** across all five files (every `client_id`, `card_id`, and `mcc` maps cleanly). Seven structural quality anomalies required explicit engineering rules before analytics:

| Quality Issue Observed | Affected Scope | Engineering & Modeling Remediation Applied |
|---|---|---|
| **Currency Formatted as Text** | `amount`, `yearly_income`, `per_capita_income`, `total_debt`, `credit_limit` | Stripped `\$` and comma characters in ETL via `clean_currency()` and cast cleanly to SQL `DECIMAL(10,2)` / `DECIMAL(12,2)`. |
| **Negative & Zero Amounts** | `660,049` refunds (`4.96%`) + `10,639` zero rows | Retained refunds with explicit `is_refund = 1` flag to preserve Gross Purchase Sales vs. Net Portfolio Volume integrity. |
| **Structural Location Nulls** | `~1.56M` null states/cities; `~1.65M` null zips | Aligned closely with virtual payments (`1.56M` Online); imputed missing city/state as `'ONLINE'`, `zip` as `'N/A'`, and stripped float `.0` suffixes. |
| **Sparse Decline / Error Field** | `~98.4%` NULL rows in `errors` | Imputed nulls as `'No Error'` so OLAP grouping filters work cleanly without NULL bucket fragmentation. |
| **Partial Target Labeling (33%)** | `4,390,952` unlabeled transactions | Stored three explicit states (`is_fraud = 1 / 0 / NULL`) in SQL Server; strictly excluded unlabeled records from supervised training and evaluation. |
| **Sensitive PII & Constant Fields** | `card_number`, `cvv`, `card_on_dark_web` | Excluded `card_number` and `cvv` at warehouse ingest (zero-PII compliance) and dropped zero-variance `card_on_dark_web` (all `No`). |
| **Generator Provenance & Partial 2019** | `Italy` (`65.04%` fraud), `2019` stops Oct 31 | Documented synthetic geographic concentration via dedicated ablations in Section 4.4 and labeled `2019` KPIs as Jan–Oct YTD throughout BI views. |

> **Portfolio Provenance & Generalization Disclosure:** Because this dataset originates from an anonymized card-simulator benchmark, cross-border anomalies such as `Italy` (`3,061` fraud out of `4,706` transactions = `65.04%`; accounting for 100% of 2019 labeled fraud cases) reflect synthetic benchmark planting. Section 4.4 systematically quantifies this signal rather than hiding it.

### 1.3 Ten-Year Transaction Volume & Labeled Coverage Audit (2010–2019)

Evaluating annual volume alongside label coverage confirms two structural properties critical to downstream BI and ML modeling: (1) label sampling stays uniformly at **`~67.0%`** across all ten years (zero temporal labeling bias), and (2) `2019` ends on October 31 (10 months YTD), explaining the apparent `-17.03%` annual volume drop while fraud rate remains active at `0.1750%`.

| Fiscal Year | Transactions | Net Volume | Avg Purchase | Labeled Tx (`~67%`) | Fraud Cases | Fraud Rate | YoY Vol Growth |
|---|---:|---:|---:|---:|---:|---:|---:|
| **2010** | `1,240,880` | `\$54.23M` | `\$51.68` | `831,529` | `2,573` | **`0.3094%`** | Baseline |
| `2011` | `1,290,770` | `\$55.78M` | `\$50.98` | `863,428` | `37` | `0.0043%` | `+2.85%` |
| `2012` | `1,321,672` | `\$56.83M` | `\$50.64` | `885,421` | `923` | `0.1042%` | `+1.89%` |
| `2013` | `1,352,808` | `\$58.28M` | `\$50.71` | `907,304` | `1,337` | `0.1474%` | `+2.56%` |
| `2014` | `1,365,537` | `\$58.62M` | `\$50.41` | `915,073` | `664` | `0.0726%` | `+0.57%` |
| `2015` | `1,388,065` | `\$59.51M` | `\$50.38` | `930,224` | `2,189` | **`0.2353%`** | `+1.53%` |
| `2016` | `1,392,117` | `\$59.84M` | `\$50.49` | `932,762` | `2,448` | **`0.2624%`** | `+0.55%` |
| `2017` | `1,399,308` | `\$59.63M` | `\$50.13` | `937,284` | `172` | `0.0184%` | `-0.36%` |
| **2018 (Val)** | `1,394,792` | `\$59.63M` | `\$50.12` | `934,599` | `1,629` | `0.1743%` | `-0.00%` |
| **2019 YTD (Test)** | `1,159,966` | `\$49.48M` | `\$50.15` | `777,339` | `1,360` | `0.1750%` | `-17.03%` (10m) |

---

## 2. Business Problem, Stakeholders & KPIs

### 2.1 Real Market Problem & Portfolio Baseline

> **Core Problem Statement:** *How can a retail payment issuer integrate fragmented cardholder demographics, payment card portfolios, merchant category registries, geographic coordinates, and `13.31M` high-velocity transaction events to flag high-risk fraud early without overwhelming human investigators, isolate inactive or high-value customer cohorts for precision CRM, and empower both executives and risk analysts with unified BI & ML decision support?*

Retail card issuers routinely struggle with four operational blind spots: (1) **extreme class imbalance** (`~1.5` fraud events per 1,000 labeled transactions) where naive rules flood operations queues with false declines; (2) **gross vs. net revenue distortion** when negative refunds (nearly double average purchase ticket size) are mixed into volume KPIs; (3) **dormant account leakage** disguised by portfolio-wide averages; and (4) **decoupled BI & ML tooling** where dashboards lack calibrated risk scores.

| Portfolio Baseline Metric | Verified Value | Operational Scope |
|---|---:|---|
| **Gross Purchase Sales** | **`\$639.35M`** | `12,645,866` purchases (`95.04%` of records) |
| **Refund Drag** | **`-\$67.52M`** | `660,049` refunds (`4.96%` rate) |
| **Net Portfolio Volume** | **`\$571.84M`** | Verified across all 10 fiscal years (`13,305,915` transactions) |
| **Labeled Fraud Loss** | **`\$1.47M`** | `13,332` confirmed fraud cases (`0.15%` labeled rate) |

### 2.2 Target Stakeholders, Analytical Objectives & KPIs

| Stakeholder Persona | Core Business Decisions Needed | FTIP Analytical Objectives Served | Primary Tracked KPIs |
|---|---|---|---|
| **Fraud Risk & Security Ops** | Prioritize suspicious transactions for 3DS2 step-up vs. analyst review while minimizing customer friction. | Out-of-time calibrated ML scoring (`PR-AUC 0.684`), threshold trade-off simulator, Day × Hour & Geo/MCC heatmaps. | Fraud Rate (`0.15%`), Alerts / 10k Tx, Precision (`80.4%`), Recall@2K (`87.6%`) |
| **Retail Banking & Card Product** | Monitor card brand market share, EMV chip migration impact, and decline friction errors. | Brand PIVOT (`Visa / MC / Amex / Discover`), Swipe → Chip → Online trend, Decline reason Pareto. | Chip Adoption (`89.5%` cards), Brand Net Share, Top Decline Drivers |
| **Customer Analytics & CRM** | Tailor loyalty rewards to heavy spenders and reactivate dormant cardholders safely. | Unsupervised K-Means segmentation across 12 behavioral features + isolation of inactive zero-spend cohort. | Active Ratio (`60.95%`), Segment Spend & Online Share, Utilization |
| **Executive Leadership** | Track multi-year portfolio growth, refund erosion, and regional merchant exposure. | Enterprise Power BI & Streamlit executive views built directly over one conformed Star Schema. | Net Volume (`\$571.84M`), Gross-to-Net Waterfall, YoY Growth |

**Reconciliation Discipline:** Every SQL OLAP query, Power BI DAX measure, Python statistical test, and Streamlit snapshot reconciles directly against the exact `13,305,915` fact rows in `FinancialDW.gold` (e.g., 2018 net spend = `\$59,627,317.94`).

---

## 3. Data Engineering: ETL, Data Warehouse, Star Schema & OLAP

### 3.1 Hybrid Medallion Architecture (Bronze → Silver → Gold)

To respect Microsoft SQL Server Express's strict **`10 GB` database size cap** while guaranteeing repeatability on `1.35 GB` of raw CSV/JSON logs, FTIP adopts a **Medallion Flow (`Bronze → Silver → Gold`)**: conceptual raw staging (`Bronze`) and standardized/typed transformations (`Silver`) execute in streaming Python `500,000`-row chunks inside `Data_Engineering_Package/01_ETL_Pipeline/full_etl_pipeline.py` (without duplicating three `13.31M`-row tables on disk), loading only the final analytics-ready Pure Star Schema into `FinancialDW.gold` (**`~3.6 GB`** total database footprint).

### 3.2 Chunked Python ETL Pipeline & Engineered Quality Fixes

Implemented in `full_etl_pipeline.py`, the ETL executes in three deterministic phases:
1. **Static Dimension Load:** Cleans and loads `Dim_Customer` (`2,000` rows with derived `age_group`), `Dim_Card` (`6,146` rows with PII dropped), and `Dim_Date` (`3,591` dates spanning `2010–2019`).
2. **Streaming Discovery Pass:** Reads `transactions_data.csv` in `500,000`-row chunks to extract unique `(merchant_id, mcc)` tuples into `Dim_Merchant` (`109` enriched MCC labels) and location tuples into `Dim_Location` (`25,425` rows with `is_online`).
3. **Fact Bulk Insert:** Resolves all five surrogate foreign keys via $O(1)$ Python dictionaries and bulk-inserts `13,305,915` fact rows into `gold.Fact_Transactions` using SQLAlchemy `fast_executemany=True`.

**Critical Bugfix Resolved During Warehouse Hardening:** Early ETL iterations encountered foreign-key lookup failures between Pandas and SQL Server caused by float-formatted zip codes (`58523.0`) and Pandas `StringDtype` preserving `NaN` inside string columns. Applying `.fillna("N/A")` *before* `.astype(str)` alongside regex stripping (`r"\.0$"`) eliminated all lookup mismatches, achieving **100% FK match and zero NULL foreign keys across all 13.31M rows**.

### 3.3 Pure Star Schema Design, Data Dictionary & Covering Indexes

| Table (`gold`) | Grain & Role | Keys & Key Attributes |
|---|---|---|
| `gold.Fact_Transactions` | Central Fact (`13,305,915` rows; 1 row/tx) | PK: `transaction_id (BIGINT)`; 5 surrogate FKs (`customer_key`, `card_key`, `date_key`, `merchant_key`, `location_key`); `amount DECIMAL(10,2)`, `transaction_hour (0–23)`, `use_chip`, `errors ('No Error')`, `is_refund (BIT)`, `is_fraud (1/0/NULL)`, `fraud_status` |
| `gold.Dim_Customer` | Cardholder (`2,000` rows) | PK: `customer_key`; NK: `client_id`; `gender`, `current_age`, `age_group (18-25 .. 65+)`, `yearly_income`, `per_capita_income`, `total_debt`, `credit_score`, `num_credit_cards`, `latitude`, `longitude` |
| `gold.Dim_Card` | Payment Card (`6,146` rows) | PK: `card_key`; NK: `card_id`; `card_brand`, `card_type`, `has_chip (BIT)`, `credit_limit`, `acct_open_date`, `expires` (`card_number` & `cvv` excluded) |
| `gold.Dim_Date` | Calendar (`3,591` days, `2010–2019`) | PK: `date_key (YYYYMMDD)`; `full_date`, `day`, `day_of_week`, `is_weekend (BIT)`, `month`, `month_name`, `quarter`, `year` |
| `gold.Dim_Merchant` | Merchant (`150K+` pairs, `109` MCCs) | PK: `merchant_key`; NK: `merchant_id`, `mcc`; `mcc_description` (Hierarchy: `mcc → merchant_id`) |
| `gold.Dim_Location` | Geography (`25,425` rows) | PK: `location_key`; `merchant_city`, `merchant_state`, `zip`, `is_online (BIT)` (Hierarchy: `zip → city → state`) |

To eliminate full-table scans on `13.31M`-row analytical joins, **6 Covering Non-Clustered Indexes** (`02_indexing.sql`) were built on `gold.Fact_Transactions`: `IX_Fact_Date` (`INCLUDE amount, is_fraud, is_refund`), `IX_Fact_Customer`, `IX_Fact_Card`, `IX_Fact_Merchant`, `IX_Fact_Location` (each `INCLUDE amount, is_fraud`), and `IX_Fact_Fraud` on `fraud_status` (`INCLUDE amount, date_key, merchant_key, card_key`).

### 3.4 OLAP Server Architecture & Verified Operations

| Architecture Option | Storage Overhead | High-Cardinality Fit | Verdict for FTIP (`13.31M` Rows, Express `10 GB` Cap) |
|---|---|---|---|
| **ROLAP + Specialized SQL (Selected)** | `~3.6 GB` total (Zero cube duplication) | Excellent (indexes cover `25K+` locations & `150K+` merchants) | **Selected** — Evaluates `ROLLUP`, `GROUPING`, & `PIVOT` over covering indexes with native Power BI integration. |
| **MOLAP (Pre-built Cubes)** | High (Multi-GB duplication) | Poor (Severe cube explosion risk) | **Rejected** — Violates SQL Server Express `10 GB` cap across 5 sparse high-cardinality dimensions. |
| **HOLAP (Hybrid)** | Moderate | Medium | **Unnecessary** — ROLAP covering indexes already deliver sub-second executive query response. |

| OLAP Operation | Business Question Answered | Verified SQL Server Query Result (`03_olap_operations.sql`) |
|---|---|---|
| **1. SLICE** | Filter single dimension (`year = 2018`): Brand performance? | **Mastercard:** `754,077` tx (`\$30.14M`, `827` fraud) · **Visa:** `518,828` tx (`\$22.76M`, `636` fraud) · **Amex:** `\$4.78M` · **Discover:** `\$1.95M` |
| **2. DICE** | 3-dim filter (`2018–19` × `Credit` × `CA`): Top 5 MCCs? | **Money Transfer:** `\$646,120` · **Wholesale Clubs:** `\$366,539` · **Groceries:** `\$344,175` · **Drug Stores:** `\$321,506` · **Service Stations:** `\$267,142` |
| **3. ROLL-UP** | Time hierarchy (Quarter → Year → Grand Total, `2017–2018`)? | **2017:** `1,399,308` tx (`\$59,628,480.63`) · **2018:** `1,394,792` tx (`\$59,627,317.94`) · **Grand Total:** `2,794,100` tx (`\$119,255,798.57`) |
| **4. DRILL-DOWN** | State summary → channel breakdown inside `ONLINE`? | **ONLINE:** `8,779` fraud (`0.8378%`, `100%` via `Online Transaction` vs `0` on `5,788` Chip); **Italy:** `3,061` (`65.04%`); **Haiti:** `253` (`95.83%`) |
| **5. PIVOT** | Rotate 4 Card Brands into columns across `2010–2019`? | `2010` (`Visa \$20.58M` / `MC \$27.26M`) → steady expansion to `2018` (`Visa \$22.76M` / `MC \$30.14M`); `2019` Jan–Oct partial (`\$18.91M / \$24.93M`) |

![Verified OLAP Operations Report](../Data_Engineering_Package/04_Architecture_and_Designs/OLAP_Operations_Report.png)

---

## 4. Data Science: EDA, Statistical Profiling & Data Mining

### 4.1 Exploratory Data Analysis & Exact Hypothesis Testing

Computed directly from `FinancialDW.gold` via `02_EDA_and_Feature_Engineering/eda_statistics.py`, Stage 4 profiled ticket distributions, channel evolution, geographic/merchant risk concentration, and exact hypothesis tests across all **`8,914,963` labeled transactions**:

- **Purchases vs. Refunds Isolation:** `12,645,866` purchases (`95.04%`, `\$639.35M`, mean `\$50.56`) vs. `660,049` refunds (`4.96%`, `-\$67.52M`, mean `-\$102.29`) — proving refunds carry more than double the ticket size of purchases and must remain flagged via `is_refund`.
- **Severe Right-Skewed Spend (`N = 351,480` deterministic purchase sample):** Median **`\$32.71`** vs. Mean **`\$53.14`** (`Q1 \$11.21`, `Q3 \$68.82`, `P95 \$160.00`, `P99 \$361.57`, Skewness `9.18`, Kurtosis `201.3`), motivating `log1p` scaling in K-Means and relative `amount_to_limit` ratios in fraud modeling.
- **Unlabeled Parity Audit:** The `4,390,952` unlabeled rows (`33.0%`) average `\$43.03` compared to `\$42.85` for confirmed Legit transactions — confirming nearly zero label bias across years (`~67.0%` labeled every year).
- **Statistical Risk Drivers:**
  - **Ticket Severity (Welch's $t = 36.40$, $p = 1.18 \times 10^{-276}$):** Fraud tickets average **`\$110.23` vs. `\$42.85`** for Legit (**`2.57×`** severity, Mann-Whitney effect `0.317`).
  - **Channel Risk ($\chi^2 = 38,468.72$, $p < 10^{-300}$, Cramér's $V = 0.0657$):** `Online Transaction` exhibits a **`0.8409%` fraud rate** (`8,779` cases = **`65.85%` of all fraud**) vs. `0.0992%` for Chip and `0.0295%` for Swipe (**28.5× higher risk** than Swipe).
  - **Geography & MCC Extremes:** `Italy` records `65.04%` (`3,061 / 4,706`), while top risk MCCs (`>= 1,000` tx) are **Computers (`10.83%`)**, **Electronics (`8.57%`)**, **Precious Stones (`6.87%`)**, and **Furniture (`6.54%`)**.
- **Inactive Cardholder Discovery:** Aggregating the customer feature mart (`customer_features_full_2000.csv`) revealed **`1,219` active spenders (`60.95%`)** and **`781` zero-transaction accounts (`39.05%`)**, alongside key behavioral correlations (`frequency_tx × monetary_spend` $r = 0.775$; `yearly_income × avg_ticket` $r = 0.534$; `debt_to_income × age` $r = -0.430$).

![Amount Distribution and Outliers](../02_EDA_and_Feature_Engineering/charts/01_amount_distribution_and_outliers.png)
![Annual Net Volume and Fraud Rate](../02_EDA_and_Feature_Engineering/charts/02_annual_trends_and_fraud_rate.png)
![Channel and Hourly Fraud](../02_EDA_and_Feature_Engineering/charts/03_channel_and_hourly_fraud.png)
![Geography and MCC Fraud](../02_EDA_and_Feature_Engineering/charts/04_geography_and_mcc_fraud.png)
![Customer Correlation Heatmap](../02_EDA_and_Feature_Engineering/charts/05_customer_correlation_heatmap.png)

### 4.2 Unsupervised Customer Behavioral Segmentation (K-Means, k = 4)

Using **`12` behavioral features** (`txn_count`, `total_spend`, `avg_amount`, `online_share`, `chip_share`, `night_share`, `error_rate`, `refund_rate`, `distinct_mcc_count`, `distinct_merchant_count`, `cards_used`, `recency_days`) with `log1p` skewness reduction and z-score standardization across the `1,219` active cardholders, **K-Means (`k = 4`)** delivered the cleanest operational partition in the actionable range `k = 3..6` (**Silhouette `0.171`**), decisively outperforming **Gaussian Mixture Models (`0.115` at `k = 4`)** and traditional **RFM quartiles (`-0.014`)**. Stability checks (`Seed ARI = 0.774`, `Bootstrap 80% ARI = 0.676`) confirm core clusters hold cleanly while the `781` dormant cardholders are isolated separately in `customer_segments_complete_2000.csv`.

| ID | Segment Name | Customers | Avg Txns | Avg Spend (`$`) | Online % | Avg Income | Credit Score | 2019 Fraud % |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| `0` | **Dormant formerly active** | `14` | `5,976` | `\$293,252` | `10.3%` | `\$46,253` | `676.0` | `0.000%` |
| `1` | **Core active high-spend** | `713` | `11,798` | `\$617,592` | `6.6%` | `\$49,677` | `716.4` | `0.183%` |
| `2` | **Moderate chip-leaning** | `353` | `7,181` | `\$264,767` | `7.8%` | `\$34,301` | `710.7` | **`0.211%`** |
| `3` | **Digital-first power users** | `139` | `16,370` | `\$729,807` | **`37.3%`** | `\$49,089` | `707.1` | **`0.105%`** |
| `—` | **Inactive — no transactions** | `781` | `0` | `\$0` | `—` | Isolated Cohort | `—` | `—` |

![K-Means Silhouette Selection](../03_Data_Mining/charts/kmeans_silhouette.png)
![2019 Fraud Rate by Customer Segment](../03_Data_Mining/charts/fraud_rate_by_segment.png)

### 4.3 Supervised Fraud Detection (Leak-Free HistGradientBoosting)

FTIP enforces a **strict temporal out-of-time evaluation protocol**: training on `2010–2017` (all fraud + `600k` legit with balanced class weights), fitting threshold tuning & **Isotonic Regression calibration** solely on `2018`, and testing once on untouched `2019` at genuine **`0.175%` prevalence** (`777,339` transactions, `1,360` fraud). Crucially, **`7` static present-day snapshot attributes** (`current_age`, `yearly_income`, `total_debt`, `credit_score`, `num_credit_cards`, `age_group`, `amount_to_income`) were audited and removed to prevent future-snapshot leakage, delivering `fraud_model_final.joblib` on **`14` clean features**.

| Model Family (2019 Real-Prevalence Evaluation) | Precision | Recall | F1 | PR-AUC | ROC-AUC | Alerts / 10k | Recall@2K |
|---|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression (Baseline) | `8.3%` | `31.0%` | `0.131` | `0.057` | `0.973` | `65.4` | `—` |
| Random Forest (One-Hot Temporal) | `3.4%` | `67.2%` | `0.065` | `0.023` | `0.963` | `343.7` | `—` |
| `HistGradientBoosting` (Retired — 21 Features w/ Snapshot) | `80.7%` | `66.8%` | `0.731` | `0.729` | `0.9989` | `14.5` | `86.7%` |
| **`HistGradientBoosting` FINAL (14 Leak-Free Features)** | **`80.4%`** | **`65.4%`** | **`0.722`** | **`0.684`** | **`0.9989`** | **`14.2`** | **`87.6%`** |

2018-fitted **Isotonic Regression calibration** slashes the 2019 Brier score from `0.02784` (raw) to **`0.00064`** (`mean calibrated = 0.178%` vs. `0.175%` actual), while achieving Confusion Matrix counts of `TP = 890`, `FP = 217`, `FN = 470`, `TN = 775,762` at the frozen 2018 F1-optimal cutoff (`0.9875`).

![2019 Precision-Recall Curve](../03_Data_Mining/charts/pr_curve_2019.png)
![Stage 5 Fraud Rate by Channel](../03_Data_Mining/charts/fraud_rate_by_channel.png)
![Stage 5 Hourly Fraud Rate](../03_Data_Mining/charts/fraud_rate_by_hour.png)
![Stage 5 Annual Fraud Rate](../03_Data_Mining/charts/fraud_rate_by_year.png)

### 4.4 Ablation Audits, Explainability, Association Rules & Economics

- **Permutation Importance & Leakage Control:** Global permutation importance ranks `merchant_state` (**`0.880`** PR-AUC drop) and `mcc_description` (**`0.741`**) far above `amount` (`0.0325`), `transaction_hour` (`0.0219`), `hour_cos` (`0.0110`), and `amount_to_limit` (`0.0041`). Removing the 7 future-snapshot columns lowers 2019 PR-AUC slightly (`0.729 → 0.684`) while improving Recall@2K (`86.7% → 87.6%`).
- **Synthetic Geo Isolation & Explainability:** Beta-Binomial Empirical Bayes shrinkage (prior strength `1,000`) stabilizes tiny noisy MCCs (*Cruise Lines* `59.8%` raw → `13.0%` posterior). Outside `Italy` in 2019 (`775,741` rows), false alerts remain tiny at **`2.36 / 10k`** (`183` alerts) at threshold `0.9875`. Association rules demonstrate historical `online & refund` triggers (`Lift 64.4` in `2010–2017`) yield `0` hits in `2019` due to benchmark drift.

| 2019 Ablation Variant | PR-AUC | ROC-AUC | Rec@2K |
|---|---:|---:|---:|
| `before_with_snapshot` (`21` cols) | `0.7286` | `0.9989` | `86.7%` |
| **`after_no_snapshot_FINAL` (`14` cols)** | **`0.6844`** | **`0.9989`** | **`87.6%`** |
| `online_as_missing_keep_italy` | `0.6785` | `0.9989` | `87.5%` |
| `italy_indicator_only` | `0.6738` | `0.9980` | `78.6%` |
| `no_state_mcc_plus_behavioral` | `0.0316` | `0.9644` | `—` |
| `no_merchant_state_at_all` | `0.0114` | `0.8526` | `3.3%` |

| 2019 Error Outcome (`0.9875` Cutoff) | Count | Avg `$` | Channel Split (Chip / Online / Swipe) |
|---|---:|---:|---|
| **Caught Fraud (TP)** | `890` | `\$105.10` | `817` Chip / `0` Online / `73` Swipe |
| Correct Legit (TN) | `775,762` | `\$42.53` | `550,633` / `93,619` / `131,510` |
| **False Alerts (FP)** | `217` | **`\$283.56`** | `34` Chip / **`183` Online** / `0` Swipe |
| **Missed Fraud (FN)** | `470` | `\$48.65` | `421` Chip / `0` Online / `49` Swipe |

**Operating Threshold Economics (`2019`):**

| Threshold Policy | Precision | Recall | F1 | Alerts / 10k | 2019 Outcome (`TP / FP / FN`) | Total Cost (`FN=50×`) | Recommended Routing Action |
|---|---:|---:|---:|---:|---|---:|---|
| **`0.95` *(Operating Target)*** | `31.2%` | **`92.8%`** | `0.467` | `52.0` | `1,262 / 2,782 / 98` | **`8,944` (Min)** | Automated 3DS2 / SMS OTP step-up verification |
| `0.98` *(Balanced Review)* | `73.5%` | `82.1%` | **`0.776`** | `19.5` | `1,117 / 402 / 243` | `13,669` | Priority manual analyst review queue |
| `0.9875` *(2018 Frozen F1)* | **`80.4%`** | `65.4%` | `0.722` | **`14.2`** | `890 / 217 / 470` | `24,607` | Immediate authorization hold + analyst call |

---

## 5. Business Intelligence & Interactive Analytics

### 5.1 Enterprise Power BI Dashboard Suite (Direct Star Schema Model)

The enterprise Power BI deliverable connects directly to the five conformed dimensions and central fact table in `FinancialDW.gold`, exposing DAX measures for Net Volume, Gross Sales, Refund Drag, Fraud Rate, Ticket Severity Ratio, and K-Means segment filtering across four synchronized interactive views ([Open Live Power BI Report](https://app.powerbi.com/view?r=eyJrIjoiY2Y0MTVjYzQtNWQ5ZS00NjAwLTk4NWItNTY0YWVmM2QxMDYwIiwidCI6ImVhZjYyNGM4LWEwYzQtNDE5NS04N2QyLTQ0M2U1ZDc1MTZjZCIsImMiOjh9) · [Download `.pbix` & `FinancialDW.bak`](https://drive.google.com/drive/folders/1_dLo3-LjtM6DREf_w8OVtJhlzuxJtZFw)):

1. **`01 | Executive Overview`:** `\$571.84M` Net Volume, `13.31M` Tx, `0.15%` Fraud Rate, Brand Mix (`57.03%` Debit / `39.49%` Credit), EMV Chip shift (`2015–19`), and Gross-to-Net Waterfall.
2. **`02 | Fraud & Risk Intelligence`:** `13.33K` Confirmed Fraud, `\$1.47M` Exposure, `\$110.23` vs `\$42.91` ticket severity, Channel × Card Risk Matrix, Day × Hour Heatmap & Decline Reasons (`130.9K` Insufficient Balance).
3. **`03 | Customers & Segments`:** Income vs. Spend scatter across `2,000` holders, Credit Score Tier boxplot, Behavioral Segment Profiles, and Age Cohort channel adoption.
4. **`04 | Geo & Merchant Footprint`:** `1.56M` Online Tx (`\$89.20M`), 50-State choropleth, Cardholder geolocation map, Top MCCs (Money Transfer `\$53.16M`), and Top 15 Cities (Houston `\$6.6M`).

> **Version Synchronization Note:** The archived `.pbix` snapshot reflects an earlier intermediate clustering export (`781 / 616 / 575 / 28`), whereas the live Python Streamlit application and Stage 5 ML exports serve the finalized `k = 4` reproducible K-Means segments (`781` Inactive / `713` Core / `353` Moderate / `139` Digital / `14` Dormant). *(Full high-resolution screenshots of all 4 Power BI views are embedded in `docs/Final_Documentation.pdf` pages 13–14).*

### 5.2 Streamlit + Plotly Dual-Mode BI & ML Decision Platform

Built in `04_Dashboards/app.py` and deployed publicly at [Streamlit Cloud App](https://financial-transaction-intelligence-brhdzxz38gzmobpexdo6qb.streamlit.app/), the web platform pairs the Power BI executive visual language (plus Dark/Light theme switcher and global slicers) with a resilient dual-source backend:
- **Local Live SQL Mode:** Connects natively via `pyodbc` (ODBC Driver 17) directly to `FinancialDW.gold` on Windows SQL Server Express.
- **Cloud Snapshot Mode:** Automatically serves **`13` pre-aggregated Zstd Parquet & JSON caches** generated by `build_cache.py` (**`7.94 MB` total**) on Streamlit Community Cloud.

| Streamlit Page | Backing Snapshot / SQL Views (`7.94 MB` Total) | Interactive Analytical Widgets & Decisions Enabled |
|---|---|---|
| **01 \| Executive Overview** | `snap_cube.parquet` + global year/quarter/channel/brand/status slicers (`snap_dim_values.json`) | 5 Executive KPI cards, monthly Volume vs. Count dual-axis chart, Card Type donut, multi-year Swipe → Chip → Online migration, and Gross-to-Net Waterfall. |
| **02 \| Fraud & Risk Intel** | `snap_mcc.parquet`, `snap_heatmap.parquet`, `snap_errors.parquet`, `snap_audit_top.parquet` | Fraud Ticket Severity multiplier, Channel × Card Risk Matrix, Top 10 High-Risk MCCs, Day × Hour Heatmap, Decline Reason Pareto, and Top-20 Fraud Audit Log. |
| **03 \| Customers & Segs** | `snap_customers_base.parquet`, `snap_customer_activity.parquet`, `snap_age_channel.parquet`, `snap_cards_dim.parquet`, `snap_card_usage.parquet` | Income vs. Spend scatter colored by final `k = 4` K-Means clusters (`customer_segments_complete_2000.csv`), Credit Tier boxplot, Age Cohort channel bar, and EMV chip share. |
| **04 \| Geo & Merchants** | `snap_geo_state.parquet`, `snap_geo_city.parquet`, `snap_mcc.parquet` | 50-State physical POS Choropleth, cardholder Income Lat/Long map, Top-20 MCC Treemap, and Top-15 US Cities spend leaderboard. |
| **05 \| ML Decision Lab** | `fraud_model_final.joblib` + `permutation_importance.csv` + `threshold_cost_table.csv` + `association_rules_fraud.csv` | Out-of-time 2019 KPI strip, leakage ablation audit, interactive Threshold Simulator, Association Rule Explorer, and Live 14-Feature Scorer (`Raw Score` + `Calibrated Prob` → `Hold / 3DS2 / Allow`). |

**Runtime Parity & Live Scoring Contract (`predict_demo.py` Parity):** Given `11` user-supplied transaction attributes (`amount`, `transaction_hour`, `is_weekend`, `is_refund`, `has_chip`, `credit_limit`, `use_chip`, `card_brand`, `card_type`, `mcc_description`, `merchant_state`), Page 05 computes `amount_to_limit`, `hour_sin`, and `hour_cos` identically to Stage 5 training — scoring e.g. `\$2,400 Online Computers Italy 02:00` as **ALERT** vs. `\$42 Chip Grocery CA 12:00` as **ALLOW**.

---

## 6. Strategic Business Recommendations & Roadmap

Synthesizing every SQL OLAP audit, EDA hypothesis test, K-Means behavioral profile, and leak-free ML evaluation yields six prioritized, quantified business initiatives organized by execution horizon:

| Horizon | Strategic Initiative | Target Owner | Concrete Actionable Execution | Measurable KPI Target |
|---|---|---|---|---|
| **Immediate (`0–3 Months`)** | **1. Dual-Threshold Risk-Based Routing** | Fraud Ops & Risk Engineering | Deploy `fraud_model_final.joblib` in two tiers: **`>= 0.98`** (`73.5–80.4%` precision) routes to priority hold + analyst review; **`0.95–0.98`** triggers automated frictionless 3DS2 / SMS OTP challenge. | Capture up to **`92.8%`** of fraud while capping manual analyst queue near **`14–20` alerts/10k tx**. |
| **Immediate (`0–3 Months`)** | **2. Online & High-Risk MCC Guardrails** | Card Product & Cyber Security | Enforce mandatory step-up authentication on `Online Transaction` (drives **`65.85%`** of all fraud at `0.841%`) and high-posterior-risk MCCs (`5045 Computers`, `5732 Electronics`, `5094 Precious Stones`), especially for **Segment 2** (`0.211%` 2019 rate). | Protect low-fraud **Segment 3** (`\$729.8K` avg spend, `0.105%` fraud) while reducing online loss exposure (`\$1.47M` baseline). |
| **Immediate (`0–3 Months`)** | **3. Legit-Ticket & Refund Audit Rules** | Fraud Ops Analytics | Combine calibrated risk score with channel & merchant context instead of dollar amount alone — eliminating unnecessary blocks on legitimate high-ticket Online/Electronics orders (`\$283.56` avg FP) while flagging `\$48.65` probe fraud and double-size `-\$102.29` refund anomalies. | Cut false declines in `Online Transaction` (currently `183 / 217` FPs) and prevent return-abuse leakage. |
| **Medium-Term (`3–6 Months`)** | **4. Reactivate 781 Dormant Accounts** | CRM & Growth Marketing | Target the **`39.05%` inactive cohort** (`781` zero-tx holders) and **`14` Segment 0** lapsed accounts with zero-fee activation incentives, Apple/Google Pay provisioning, and EMV chip upgrade outreach for the `646` legacy non-chip cards. | Increase active cardholder ratio from **`60.95% → >75%`** without degrading portfolio credit score (`716` avg in Core). |
| **Medium-Term (`3–6 Months`)** | **5. Telemetry Expansion & Rolling Segments** | Data Engineering | Upgrade `Fact_Transactions` ETL ingestion to capture **minute/second timestamps**, **device/IP fingerprints**, and **session IDs**; migrate static 10-year K-Means clustering to a **quarterly rolling 12-month window**. | Unlock sub-minute velocity ML features (`>0.032` non-geo PR-AUC baseline) and real-time cohort migration tracking. |
| **Long-Term (`6–12 Months`)** | **6. Live Retraining & MLOps Drift Control** | Data Science & Governance | Retrain `HistGradientBoosting` on verified production chargeback feeds (removing synthetic `Italy` planting dependency); continuously track weekly alerts/10k, reviewed-alert precision, and calibrated Brier score (`0.00064` baseline). | Prevent silent concept drift across markets and maintain calibrated probability reliability in production. |

---

## 7. Conclusion, Limitations & Deliverables Map

### 7.1 Synthesis of End-to-End Capstone Achievements

The **Financial Transaction Intelligence Platform (FTIP)** demonstrates how disciplined MIS architecture turns `1.35 GB` of noisy, unlinked raw payment records into a coherent enterprise intelligence stack. Starting from rigorous referential profiling across **`13,305,915` transactions**, the team engineered a zero-orphan Star Schema in Microsoft SQL Server within a compact **`~3.6 GB`** footprint, validated sub-second ROLAP operations across all five multidimensional operations, uncovered exact statistical risk and refund asymmetries via Python EDA, isolated **`781` dormant cardholders** alongside four distinct behavioral clusters via K-Means, and delivered a leak-free, isotonic-calibrated `HistGradientBoosting` fraud engine (**`0.684` PR-AUC**, **`0.9989` ROC-AUC**, **`87.6%` Recall@2K**, **`0.00064` Brier**) embedded directly into live Power BI and Streamlit dashboards.

### 7.2 Transparent Summary of Methodological Limitations

- **Data & Benchmark Constraints:**
  1. *Synthetic Geo Footprint:* Historical `Italy` fraud concentration (`100%` of 2019 labeled fraud) reflects synthetic benchmark design; live bank deployment requires retraining on organic chargebacks.
  2. *Hour-Only Timestamps:* Missing minute/second precision and device/IP telemetry limits rapid burst-attack detection.
  3. *Partial 2019 Year:* Records conclude on `2019-10-31` (10 months YTD), requiring calendar adjustment in YoY BI comparisons.
- **Analytical Scope Boundaries:**
  1. *Static 10-Year Clustering:* K-Means aggregates 2010–2019 history; production CRM requires quarterly rolling windows.
  2. *Unlabeled 33% Portion:* Preserved cleanly as `NULL` in SQL Server BI metrics and safely excluded from supervised training/testing.
  3. *Decision-Support Boundary:* `fraud_model_final.joblib` serves calibrated advisory risk scores for human analyst / 3DS2 workflows.

### 7.3 Final Deliverables Traceability & Live Access

| Capstone Deliverable | Repository Location / Live Link | Verified Status |
|---|---|---|
| **Data Warehouse, ETL & OLAP Scripts** | `Data_Engineering_Package/` (`full_etl_pipeline.py`, `01_ddl_schema.sql`, `02_indexing.sql`, `03_olap_operations.sql`) | Complete · `13.31M` Rows |
| **Python Statistical EDA & Feature Mart** | `02_EDA_and_Feature_Engineering/` (`eda_statistics.py`, `12` CSV tables, `5` Charts) | Complete · Exact Tests |
| **Data Mining Models, Audits & Model Card** | `03_Data_Mining/` (`kmeans_segments.py`, `final_fix_analysis.py`, `fraud_model_final.joblib`, `BIDM_Model_Card.md`) | Complete · Verified Tests |
| **Streamlit + Plotly Web App & ML Lab** | [Live Streamlit Deployment](https://financial-transaction-intelligence-brhdzxz38gzmobpexdo6qb.streamlit.app/) (`04_Dashboards/app.py` + `7.94 MB` cache) | Live Online |
| **Power BI Executive Report & SQL Backup** | [Live Power BI](https://app.powerbi.com/view?r=eyJrIjoiY2Y0MTVjYzQtNWQ5ZS00NjAwLTk4NWItNTY0YWVmM2QxMDYwIiwidCI6ImVhZjYyNGM4LWEwYzQtNDE5NS04N2QyLTQ0M2U1ZDc1MTZjZCIsImMiOjh9) · [Google Drive (`.pbix` + `.bak`)](https://drive.google.com/drive/folders/1_dLo3-LjtM6DREf_w8OVtJhlzuxJtZFw) | Live Online |
| **Source Repository & Final Monograph** | [github.com/abdalahkhaled/financial-transaction-intelligence](https://github.com/abdalahkhaled/financial-transaction-intelligence) ([`docs/Final_Documentation.pdf`](./Final_Documentation.pdf)) | Final Monograph |

---

*Submitted by the **FTIP Capstone Team** (11 Members — 4th Year MIS, Faculty of Business, Alexandria University) under the Academic Supervision of **Prof. Ghada El-Khayat** and Practical Guidance of **Ms. Rodina Elfeky**.*

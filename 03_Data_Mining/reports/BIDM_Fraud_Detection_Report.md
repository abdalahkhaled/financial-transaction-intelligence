# Financial Transaction Intelligence Platform
## Fraud Detection Report — Data Science

### 1. Objective
Build a classification model that flags potentially fraudulent card transactions early enough for review, while keeping false alerts low enough for an operations team to handle. Classification is the suitable technique because historical transactions already carry Fraud/Legit labels: the model learns from labelled examples and predicts the label of a new transaction.

### 2. Data
- Source: `FinancialDW.gold` star schema (Fact_Transactions joined to Customer, Card, Merchant, Location and Date dimensions).
- Fact table: 13,305,915 transactions (2010-01-01 to 2019-10-31).
- Labelled transactions used for supervised learning: 8,914,963 (13,332 Fraud, 8,901,631 Legit; fraud rate 0.15% of labelled rows).
- Unlabelled transactions (4,390,952) were excluded from training and evaluation; they were never treated as legit.
- Final delivered model features: amount and amount relative to credit limit, transaction hour (with cyclical encoding), channel, refund flag, card brand/type/chip/credit limit, merchant category, merchant state and weekend indicator. Current customer snapshot features (age, income, debt, credit score, number of cards, age group) were tested in an earlier variant and removed from the delivered model (section 4.3). Transaction IDs and surrogate keys were not used as features. Card number and CVV are absent from the warehouse and were not used.

### 3. Method
- Temporal evaluation to imitate real deployment: train on 2010-2017, choose the decision threshold on 2018, test once on 2019. Validation and test sets keep the real fraud prevalence.
- Because fraud is rare, training used all fraud rows up to 2017 plus a fixed random sample of 600,000 legit rows, with balanced class weights.
- Two models were compared: Logistic Regression (simple baseline) and HistGradientBoosting (tree boosting). Missing values were imputed inside the pipeline; categorical variables were encoded inside the pipeline, so the saved model can score new transactions directly.
- The threshold was selected on 2018 by maximising F1, then frozen before testing on 2019.
- Accuracy is not reported as the headline metric: predicting "legit" for everything already scores about 99.85%. Precision, Recall, F1, PR-AUC, ROC-AUC, confusion matrix and alerts per 10,000 transactions are reported instead.

### 4. Results (2019 test set: 777,339 transactions, 1,360 fraud)
| Model | Precision | Recall | F1 | PR-AUC | ROC-AUC | Alerts / 10k |
|---|---|---|---|---|---|---|
| Logistic Regression | 0.083 | 0.310 | 0.131 | 0.057 | 0.973 | 65.4 |
| HistGradientBoosting (final, no snapshot) | **0.804** | **0.654** | **0.722** | **0.684** | **0.999** | **14.2** |

Final model confusion matrix: 775,762 true legit, 217 false alerts, 470 missed fraud, 890 caught fraud. About 80% of its alerts are real fraud and it catches about two thirds of fraud while raising roughly 14 alerts per 10,000 transactions. An earlier variant including current customer snapshot features scored PR-AUC 0.729; it was retired for the leakage reason in section 4.3.

An earlier team baseline (Random Forest on a down-sampled random split) reported Recall 0.90 and Precision 0.64, but its test set had an artificial fraud share of 5.66% and mixed years/customers across train and test, so those numbers are not directly comparable with the temporal, real-prevalence evaluation above. Re-run under this report's temporal protocol with proper one-hot encoding, Random Forest reached only Precision 0.034, Recall 0.672 and PR-AUC 0.023, confirming HistGradientBoosting as the stronger model on this data.

![Precision-recall curve on the 2019 test set](charts/pr_curve_2019.png)

*Figure 1: Precision-recall curve of the earlier with-snapshot variant (2019, PR-AUC 0.729). The delivered no-snapshot model scores PR-AUC 0.684 (section 4.3).*

### 4.1 Ablation: where does the performance come from?
Each variant below was retrained and re-thresholded under the identical temporal protocol (2019 test):

| Variant | Precision | Recall | F1 | PR-AUC |
|---|---|---|---|---|
| Full HistGradientBoosting (retired with-snapshot variant) | 0.807 | 0.668 | 0.731 | 0.729 |
| Without merchant state | 0.035 | 0.026 | 0.030 | 0.012 |
| Without merchant category | 0.752 | 0.624 | 0.682 | 0.719 |
| Without state and category | 0.003 | 0.002 | 0.003 | 0.003 |
| Without current customer snapshot features | 0.804 | 0.654 | 0.722 | 0.684 |
| No state/category + prior-behaviour features | 0.034 | 0.457 | 0.063 | 0.032 |

Merchant state is the dominant planted signal: removing it collapses performance, while removing current customer snapshot features (age, income, debt, credit score) costs little, so snapshot leakage is not the source of the headline score. Adding strictly-prior behavioural features (customer transaction history, amount versus prior mean, days since previous transaction, same-day count, new merchant/category/state flags) improves the no-location model tenfold in PR-AUC (0.003 to 0.032) but remains far below the full model. The honest conclusion is that fraud in this dataset was generated mainly from the Italy location signal specifically (section 4.3 separates it from the ONLINE encoding), not from customer behaviour.

### 4.2 Threshold, calibration and error analysis
The validation-chosen threshold (0.987) maximises F1 on 2018 but is not the economic optimum. On 2019, a threshold of 0.95 catches 92.7% of fraud at 47.4 alerts per 10,000 with far lower illustrative total cost (missed fraud costed at 50x review), and 0.98 gives higher test F1 (0.763). The operating threshold should therefore be set from missed-fraud cost and review capacity, not F1 alone. Scores rank transactions excellently (all 2019 fraud sits in the top score decile) but are not calibrated probabilities: mean score in that decile is 0.436 against an actual fraud rate of 1.75%, a consequence of balanced training. Treat the raw output as a risk ranking. Isotonic calibration fitted on 2018 only has been applied and evaluated in section 4.3; quote probabilities only from that calibrated output. Error analysis shows false alerts are high-value transactions (average $296) while missed fraud is low-value (average $37), so review rules should not rely on amount alone.

### 4.3 Final delivered model (snapshot features removed)
Following expert review, the delivered model removes current customer snapshot features (current age, yearly income, total debt, credit score, number of cards, age group, amount-to-income), which are a present-day snapshot applied to historical transactions. Under the identical temporal protocol, PR-AUC moves from 0.729 to 0.684 and threshold recall from 0.668 to 0.654, while Recall@1000 alerts is unchanged at 0.602 and Recall@2000 improves from 0.867 to 0.876. The cleaner model is therefore delivered. Separating the ONLINE encoding inside merchant_state from the Italy signal shows ONLINE encoding contributes little (PR-AUC 0.678 when set missing), an Italy-only indicator retains most performance (PR-AUC 0.674), and removing merchant state entirely collapses PR-AUC to 0.011. The planted signal is therefore Italy specifically, not the online encoding. Isotonic calibration fitted on 2018 only reduces 2019 Brier score from 0.0278 to 0.00064, with mean calibrated probability 0.00178 against an actual fraud rate of 0.00175; calibrated probabilities may be quoted only with that calibration step stated.

### 5. What drives the model
Permutation importance on 2019 data shows merchant state and merchant category dominate, followed by transaction hour and amount. The underlying patterns are extreme:
- Italy: 4,706 labelled transactions, 65.0% fraud, contributing 23.0% of all fraud.
- Online transactions: 0.84% fraud rate and 65.8% of all fraud cases, versus 0.099% for chip and 0.029% for swipe.
- Highest-risk merchant categories include computers/electronics, precious stones and metals, furniture and digital games; Department Stores contribute the largest fraud volume (16.9% of cases).
- Some large categories (tolls, utilities) contain zero fraud.

![Fraud rate by channel](charts/fraud_rate_by_channel.png)

*Figure 2: Online transactions carry the highest fraud rate and most fraud volume.*

![Fraud rate by hour](charts/fraud_rate_by_hour.png)

*Figure 3: Fraud rate by transaction hour.*

![Fraud rate by year](charts/fraud_rate_by_year.png)

*Figure 4: Labelled fraud rate by year; sharp swings indicate labelling/generation changes, not a smooth trend.*

The dataset is consistent with IBM's synthetic TabFormer credit-card data (Padhi et al., IBM TabFormer, arXiv:2011.01843), for which later audits document that test-period fraud concentrates abroad, mainly in Italy, after an earlier mostly-online pattern. Our ablation finding therefore corroborates a known property of this synthetic dataset rather than a newly discovered real-world fraud pattern, and the model must be read as a benchmark on synthetic data.

### 6. Limitations
- The Italy/online/category patterns are far stronger than real-world fraud behaviour and are consistent with synthetic data generation. The model's high scores partly reflect learning these planted patterns; performance on genuinely new fraud behaviour would be lower.
- Fraud labelling is uneven across years (for example 2011 and 2017 have very few labelled fraud cases), so year-to-year comparisons must be read with care.
- The fact table stores date and hour only, so minute-level velocity features (for example, many transactions within minutes) could not be built.
- The threshold optimises F1; a bank would set it from the monetary cost of missed fraud versus analyst review cost, and would likely review a lower threshold to raise recall.
- Feature importance shows association inside this dataset, not causation.

### 7. Recommendations
1. Route online transactions and the highest-risk merchant categories to stronger checks (for example step-up authentication), since they carry most fraud volume.
2. Investigate the Italy pattern with the data owners before acting on geography alone; if it is a data artefact, exclude or cap that signal and retrain.
3. Monitor alerts per 10,000 and precision weekly after deployment, and re-tune the threshold against review capacity.
4. Add minute-level timestamps and device/session data in future data collection to enable velocity features.

### 8. Deliverables
Training code (src/final_fix_analysis.py), saved model (outputs/fraud_model_final.joblib), metrics (outputs/final_fixes/metrics.json), insights tables and charts (outputs/insights/). Merchant-category rankings use categories with at least 1,000 transactions unless stated otherwise.


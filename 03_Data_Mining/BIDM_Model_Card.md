# Model Card — Fraud Detection (HistGradientBoosting)

- **Purpose:** flag card transactions for fraud review. Decision support only; a human reviews alerts.
- **Training data:** labelled transactions 2010-2017 from FinancialDW.gold (all fraud + 600,000 sampled legit, balanced class weights). Unlabelled transactions excluded.
- **Evaluation:** threshold chosen on 2018, tested once on 2019 at real prevalence (777,339 transactions, 1,360 fraud).
- **Performance (final delivered model, snapshot features removed):** Precision 0.804, Recall 0.654, F1 0.722, PR-AUC 0.684, ROC-AUC 0.999, Recall@1000 alerts 0.602. The earlier with-snapshot variant scored PR-AUC 0.729.
- **Known limitation:** performance depends mainly on merchant state, a synthetic-looking planted signal (Italy 65% fraud). Without state, PR-AUC falls to 0.011; with prior-behaviour features instead, 0.032. Do not deploy on real portfolios without retraining and validation on representative data.
- **Fairness note:** age group and customer snapshot features are removed from the delivered model. Isotonic calibration fitted on 2018 only gives 2019 Brier 0.00064; uncalibrated scores are risk rankings, not probabilities.
- **Monitoring:** track alerts per 10,000, precision on reviewed alerts, and score distribution drift; re-tune threshold against review capacity and missed-fraud cost.
- **Artifacts:** `fraud_model_final.joblib` (model + isotonic calibrator + feature list) (scikit-learn pipeline; load only with a compatible scikit-learn version and only from trusted sources), `outputs/final_fixes/metrics.json`, training code `src/final_fix_analysis.py`.

# Stage 4-5 Enhancements Appendix

> The delivered models and their headline numbers are unchanged from the two reports; this appendix documents the additional analyses, their thresholds, and the limits of their comparisons.

## 1. Italy-excluded evaluation — note the threshold difference

`italy_excluded_evaluation.csv` is computed at the **0.95 operating threshold** used in the demo, not at the report threshold **0.987478** chosen on 2018. Its numbers are therefore not directly comparable with the report numbers (Precision 0.804, Recall 0.654 at 0.987478).

At threshold 0.95 in 2019:

| Subset | Transactions | Fraud | Precision | Recall | FP | TP |
|---|---:|---:|---:|---:|---:|---:|
| 2019 all | 777,339 | 1,360 | 0.312 | 0.928 | 2,782 | 1,262 |
| 2019 excluding Italy | 775,741 | 0 | — | — | 2,660 | 0 |
| Italy only | 1,598 | 1,360 | 0.912 | 0.928 | 122 | 1,262 |

Key result: **all 2019 fraud (1,360 cases) occurred in Italy, with zero fraud outside Italy** in the test year. This confirms the Italy pattern is a planted signal in synthetic data, and 2019 performance mainly measures capturing that signal. At threshold 0.95 the model still raises 2,660 false alerts outside Italy, so it must not be presented as real-world performance outside the planted pattern.

## 2. Statistical tests — five tests

All are statistically significant, but effect size is what matters at this data volume:

- Amount (Mann-Whitney): rank-biserial effect 0.317 — the strongest.
- Prior customer transaction velocity (Mann-Whitney): -0.125.
- Channel x fraud (chi-square): Cramer's V 0.066.
- Hour (Mann-Whitney): -0.031.
- Year x fraud (chi-square): Cramer's V 0.025.

Documentation note: the `effect_size_cramers_v` column in `statistical_tests.csv` holds Cramer's V for the two chi-square tests only, and rank-biserial for the Mann-Whitney tests.

## 3. Segmentation method comparison — with its limits

At the same k=4: K-Means silhouette 0.171, above GMM 0.115, with RFM as a baseline at -0.014. The comparison does not prove K-Means is best in absolute terms: GMM at k=2 reached silhouette 0.232, and BIC rises at k=5 before falling at k=6. The correct justification: k=4 was chosen for actionability and segment interpretability, and within that constraint K-Means beat the alternatives at the same k.

## 4. Merchant-category Beta-Binomial risk

Estimated with 95% credible intervals for each of the 109 categories, using a prior centred on the overall rate with strength 1,000 equivalent transactions, so small categories shrink toward the overall rate instead of being ranked by misleading raw rates. Example: Cruise Lines raw rate 59.8% (165 of 276) becomes 13.0% after shrinkage, credible interval 11.3-14.9%. The prior strength is a documented choice that must be stated when presenting the ranking.

## 5. Interpretable rule tree

A depth-3 tree on Italy, online, amount, hour and related indicators, trained on pre-2018 fraud with a 600,000 legit sample and evaluated in 2019 at threshold 0.5: Precision 0.673, Recall 0.936, PR-AUC 0.832. It is an explainable rule summary, not the delivered model, and its high performance comes from the Italy leaf itself, so it must not be presented as an alternative or improvement over the final model (PR-AUC 0.684).

## 6. Deliberately excluded techniques

Text Mining, because there is no text column; Forecasting, because there is no timestamp finer than the hour and the data are generated; and Association as a core technique, because there is no product basket.

## False-alert burden outside Italy

Recall outside Italy in 2019 cannot be computed because there is no fraud there. The measured alternative: at the frozen threshold 0.987478 the model raised 183 false alerts outside Italy, 2.36 per 10,000 transactions, and at the 0.95 operating threshold it raised 2,660 alerts, 34.29 per 10,000.

## Association rules

Rules learned from 2010-2018 and evaluated in 2019. The highest lift was 64.4 for the online-with-refund rule, but coverage of 2019 fraud by that highest-lift rule was zero, because the fraud pattern moved entirely to Italy. The rules are a supplementary analysis showing the pattern shift, not a core technique.

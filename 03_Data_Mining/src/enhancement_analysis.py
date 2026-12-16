"""Stage 4-5 enhancements around the frozen delivered models.

1. Final model evaluated on 2019 excluding Italy.
2. Four statistical tests (channel, amount, hour, velocity).
3. GMM (BIC) and RFM baselines compared with K-Means.
4. Beta-Binomial merchant-category fraud risk with credible intervals.
5. Depth-3 decision tree rules compared with the final model.
Outputs under outputs/enhancements/. Core models unchanged.
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import (adjusted_rand_score, average_precision_score,
                             confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score, silhouette_score)
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/enhancements"


def add_features(df):
    df = df.copy()
    df["amount_to_limit"] = df["amount"] / df["credit_limit"].replace(0, np.nan)
    df["hour_sin"] = np.sin(2 * np.pi * df["transaction_hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["transaction_hour"] / 24)
    return df


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = add_features(pd.read_parquet(ROOT / "data/fraud_labeled.parquet"))
    bundle = joblib.load(ROOT / "outputs/fraud_model_final.joblib")
    model, feats = bundle["model"], bundle["features"]
    test = df[df.year >= 2019].copy()
    test["score"] = model.predict_proba(test[feats])[:, 1]

    # 1. Italy-excluded evaluation at operating threshold 0.95
    rows = []
    for name, sub in [("2019_all", test),
                      ("2019_excluding_italy", test[test.merchant_state != "Italy"]),
                      ("2019_italy_only", test[test.merchant_state == "Italy"])]:
        pred = (sub.score >= 0.95).astype(int)
        tn, fp, fn, tp = confusion_matrix(sub.is_fraud, pred, labels=[0, 1]).ravel()
        rows.append({"subset": name, "n": len(sub), "fraud": int(sub.is_fraud.sum()),
                     "precision": precision_score(sub.is_fraud, pred, zero_division=0),
                     "recall": recall_score(sub.is_fraud, pred, zero_division=0),
                     "f1": f1_score(sub.is_fraud, pred, zero_division=0),
                     "pr_auc": average_precision_score(sub.is_fraud, sub.score) if sub.is_fraud.nunique() > 1 else np.nan,
                     "roc_auc": roc_auc_score(sub.is_fraud, sub.score) if sub.is_fraud.nunique() > 1 else np.nan,
                     "fp": int(fp), "fn": int(fn), "tp": int(tp)})
    pd.DataFrame(rows).to_csv(OUT / "italy_excluded_evaluation.csv", index=False)
    print(pd.DataFrame(rows))

    # 2. Statistical tests
    tests = []
    ct = pd.crosstab(df.use_chip, df.is_fraud)
    chi2, p, dof, _ = stats.chi2_contingency(ct)
    n = ct.values.sum(); r, k = ct.shape
    tests.append({"test": "channel x fraud chi-square", "statistic": chi2, "p_value": p,
                  "effect_size_cramers_v": np.sqrt(chi2 / (n * (min(r, k) - 1)))})
    ct = pd.crosstab(df.year, df.is_fraud)
    chi2, p, dof, _ = stats.chi2_contingency(ct)
    tests.append({"test": "year x fraud chi-square", "statistic": chi2, "p_value": p,
                  "effect_size_cramers_v": np.sqrt(chi2 / (ct.values.sum() * 1))})
    for col, name in [("amount", "amount fraud vs legit Mann-Whitney"),
                      ("transaction_hour", "hour fraud vs legit Mann-Whitney")]:
        a, b = df.loc[df.is_fraud == 1, col], df.loc[df.is_fraud == 0, col]
        u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
        tests.append({"test": name, "statistic": u, "p_value": p,
                      "effect_size_cramers_v": 2 * u / (len(a) * len(b)) - 1})
    df_sorted = df.sort_values(["client_id", "full_date", "transaction_hour"])
    df_sorted["prior_txn_count"] = df_sorted.groupby("client_id").cumcount()
    a = df_sorted.loc[df_sorted.is_fraud == 1, "prior_txn_count"]
    b = df_sorted.loc[df_sorted.is_fraud == 0, "prior_txn_count"]
    u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
    tests.append({"test": "velocity prior-count fraud vs legit Mann-Whitney",
                  "statistic": u, "p_value": p,
                  "effect_size_cramers_v": 2 * u / (len(a) * len(b)) - 1})
    pd.DataFrame(tests).to_csv(OUT / "statistical_tests.csv", index=False)
    print(pd.DataFrame(tests))

    # 3. GMM + RFM comparison
    features = ["txn_count", "total_spend", "avg_amount", "online_share",
                "chip_share", "night_share", "error_rate", "refund_rate",
                "distinct_mcc_count", "distinct_merchant_count", "cards_used",
                "recency_days"]
    log_feats = {"txn_count", "total_spend", "avg_amount", "distinct_mcc_count",
                 "distinct_merchant_count", "recency_days"}
    cdf = pd.read_parquet(ROOT / "data/customer_mart.parquet")
    X = cdf[features].copy()
    for c in log_feats:
        X[c] = np.log1p(X[c].clip(lower=0))
    Xs = StandardScaler().fit_transform(X.fillna(X.median()))
    km_labels = KMeans(n_clusters=4, n_init=20, random_state=42).fit_predict(Xs)
    comp = [{"method": "K-Means k=4 (delivered)",
             "silhouette": silhouette_score(Xs, km_labels), "bic": np.nan,
             "ari_vs_kmeans": 1.0,
             "sizes": ";".join(map(str, pd.Series(km_labels).value_counts().sort_index()))}]
    for k in range(2, 7):
        gm = GaussianMixture(n_components=k, random_state=42, n_init=2).fit(Xs)
        lab = gm.predict(Xs)
        comp.append({"method": f"GMM k={k}", "silhouette": silhouette_score(Xs, lab),
                     "bic": gm.bic(Xs), "ari_vs_kmeans": adjusted_rand_score(km_labels, lab),
                     "sizes": ";".join(map(str, pd.Series(lab).value_counts().sort_index()))})
    rfm = pd.DataFrame({
        "R": pd.qcut(cdf.recency_days.rank(method="first"), 5, labels=False),
        "F": pd.qcut(cdf.txn_count.rank(method="first"), 5, labels=False),
        "M": pd.qcut(cdf.total_spend.rank(method="first"), 5, labels=False)})
    rfm_score = (4 - rfm.R) + rfm.F + rfm.M
    rfm_labels = pd.qcut(rfm_score.rank(method="first"), 4, labels=False)
    comp.append({"method": "RFM quartiles (baseline)",
                 "silhouette": silhouette_score(Xs, rfm_labels), "bic": np.nan,
                 "ari_vs_kmeans": adjusted_rand_score(km_labels, rfm_labels),
                 "sizes": ";".join(map(str, pd.Series(rfm_labels).value_counts().sort_index()))})
    pd.DataFrame(comp).to_csv(OUT / "segmentation_method_comparison.csv", index=False)
    print(pd.DataFrame(comp))

    # 4. Beta-Binomial MCC risk, empirical-Bayes prior from overall rate
    g = df.groupby("mcc_description").is_fraud.agg(["sum", "count"]).reset_index()
    mu = df.is_fraud.mean(); strength = 1000
    a0, b0 = mu * strength, (1 - mu) * strength
    g["raw_rate"] = g["sum"] / g["count"]
    g["posterior_mean"] = (g["sum"] + a0) / (g["count"] + a0 + b0)
    g["ci_low"] = stats.beta.ppf(0.025, g["sum"] + a0, g["count"] - g["sum"] + b0)
    g["ci_high"] = stats.beta.ppf(0.975, g["sum"] + a0, g["count"] - g["sum"] + b0)
    g.sort_values("posterior_mean", ascending=False).to_csv(
        OUT / "mcc_beta_binomial_risk.csv", index=False)
    print(g.sort_values("posterior_mean", ascending=False).head(10))

    # 5. Depth-3 decision tree rules on interpretable indicators
    df["is_italy"] = (df.merchant_state == "Italy").astype(int)
    df["is_online"] = (df.use_chip == "Online Transaction").astype(int)
    test["is_italy"] = (test.merchant_state == "Italy").astype(int)
    test["is_online"] = (test.use_chip == "Online Transaction").astype(int)
    tree_feats = ["is_italy", "is_online", "amount", "transaction_hour",
                  "is_weekend", "is_refund", "amount_to_limit"]
    train = df[df.year <= 2017]
    legit = train[train.is_fraud == 0].sample(n=600_000, random_state=42)
    train_bal = pd.concat([train[train.is_fraud == 1], legit])
    tree = DecisionTreeClassifier(max_depth=3, min_samples_leaf=50,
                                  random_state=42).fit(train_bal[tree_feats],
                                                       train_bal.is_fraud)
    tscore = tree.predict_proba(test[tree_feats])[:, 1]
    tpred = (tscore >= 0.5).astype(int)
    rules = export_text(tree, feature_names=tree_feats, max_depth=3)
    (OUT / "decision_tree_rules.txt").write_text(rules)
    metrics_path = ROOT / "outputs/final_fixes/metrics.json"
    final_pr_auc = 0.684
    if metrics_path.is_file():
        metrics_data = json.loads(metrics_path.read_text(encoding="utf-8"))
        for r in metrics_data.get("results", []):
            if r.get("variant") == metrics_data.get("final_variant"):
                final_pr_auc = round(float(r["pr_auc_2019"]), 4)
                break
    summary = {"tree_precision_at_0.5": precision_score(test.is_fraud, tpred, zero_division=0),
               "tree_recall_at_0.5": recall_score(test.is_fraud, tpred, zero_division=0),
               "tree_pr_auc": average_precision_score(test.is_fraud, tscore),
               "final_model_pr_auc_2019": final_pr_auc,
               "note": "Tree is an interpretable rule summary, not the delivered model."}
    (OUT / "decision_tree_summary.json").write_text(json.dumps(summary, indent=2))
    print(rules); print(summary)
    final_additions(df=df, test=test, bundle=bundle)
    print(f"Done. Outputs in {OUT}")



# --- appended final additions: false-alert burden outside Italy + association rules ---
def final_additions(df=None, test=None, bundle=None):
    if df is None:
        df = add_features(pd.read_parquet(ROOT / "data/fraud_labeled.parquet"))
    if bundle is None:
        bundle = joblib.load(ROOT / "outputs/fraud_model_final.joblib")
    model, feats = bundle["model"], bundle["features"]
    thr = float(bundle.get("threshold_2018", bundle.get("threshold", 0.987478)))
    if test is None:
        test = df[df.year >= 2019].copy()
        test["score"] = model.predict_proba(test[feats])[:, 1]
    outside = test[test.merchant_state != "Italy"]
    for name, t in [("frozen_2018_threshold", thr), ("operating_0.95", 0.95)]:
        alerts = int((outside.score >= t).sum())
        print(name, "outside-Italy alerts", alerts, "per 10k", alerts / len(outside) * 10000)
    pd.DataFrame([{"threshold_name": n, "threshold": t,
                   "outside_italy_n": len(outside),
                   "outside_italy_fraud": int(outside.is_fraud.sum()),
                   "false_alerts": int((outside.score >= t).sum()),
                   "false_alerts_per_10k": (outside.score >= t).mean() * 10000}
                  for n, t in [("frozen_2018", thr), ("operating", 0.95)]]).to_csv(
        OUT / "false_alert_burden_outside_italy.csv", index=False)

    def items(d):
        return pd.DataFrame({
            "online": d.use_chip == "Online Transaction",
            "italy": d.merchant_state == "Italy",
            "online_state": d.merchant_state == "ONLINE",
            "night": d.transaction_hour.between(0, 5),
            "high_amount": d.amount > 100,
            "weekend": d.is_weekend == 1,
            "refund": d.is_refund == 1,
            "computers": d.mcc_description.str.contains("Computers", na=False),
            "electronics": d.mcc_description.str.contains("Electronics", na=False),
            "department": d.mcc_description.str.contains("Department Stores", na=False),
        })
    train = df[df.year <= 2018]
    Xtr, Xte = items(train), items(test)
    base = train.is_fraud.mean()
    rules = []
    cols = list(Xtr.columns)
    from itertools import combinations
    for r in (1, 2, 3):
        for combo in combinations(cols, r):
            mask = Xtr[list(combo)].all(axis=1)
            support = mask.mean()
            if support < 0.0005 or mask.sum() < 200:
                continue
            conf = train.loc[mask, "is_fraud"].mean()
            lift = conf / base
            if lift < 5:
                continue
            mte = Xte[list(combo)].all(axis=1)
            rules.append({"antecedent": " & ".join(combo), "support": support,
                          "confidence": conf, "lift": lift,
                          "train_n": int(mask.sum()),
                          "test_coverage": mte.mean(),
                          "test_fraud_covered": int(test.loc[mte, "is_fraud"].sum()),
                          "test_recall_share": test.loc[mte, "is_fraud"].sum() / test.is_fraud.sum()})
    rdf = pd.DataFrame(rules).sort_values("lift", ascending=False)
    rdf.to_csv(OUT / "association_rules_fraud.csv", index=False)
    print(rdf.head(15))

if __name__ == "__main__":
    main()

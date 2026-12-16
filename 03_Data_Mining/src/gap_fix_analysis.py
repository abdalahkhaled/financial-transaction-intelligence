"""Close expert-audit gaps on Omar's real extracts.

Fraud: feature ablations, Random Forest under the same temporal protocol,
threshold/cost table, calibration bins, and 2019 error analysis.
K-Means: k-selection chart, seed/bootstrap stability (ARI), demographic
profile. Outputs under outputs/gap_fixes/.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (adjusted_rand_score, average_precision_score,
                             confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score, silhouette_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/gap_fixes"
CHARTS = ROOT / "reports/charts"
NUMERIC = ["amount", "transaction_hour", "is_weekend", "is_refund",
           "current_age", "yearly_income", "total_debt", "credit_score",
           "num_credit_cards", "has_chip", "credit_limit",
           "amount_to_income", "amount_to_limit", "hour_sin", "hour_cos"]
CATEGORICAL = ["use_chip", "card_brand", "card_type", "mcc_description",
               "merchant_state", "age_group"]
SNAPSHOT = ["current_age", "yearly_income", "total_debt", "credit_score",
            "num_credit_cards", "age_group", "amount_to_income"]


def add_features(df):
    df = df.copy()
    df["amount_to_income"] = df["amount"] / df["yearly_income"].replace(0, np.nan)
    df["amount_to_limit"] = df["amount"] / df["credit_limit"].replace(0, np.nan)
    df["hour_sin"] = np.sin(2 * np.pi * df["transaction_hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["transaction_hour"] / 24)
    for c in NUMERIC:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def build(kind, numeric, categorical):
    pre = ColumnTransformer([
        ("num", SimpleImputer(strategy="median"), numeric),
        ("cat", OrdinalEncoder(handle_unknown="use_encoded_value",
                               unknown_value=-1), categorical)])
    if kind == "random_forest":
        clf = RandomForestClassifier(n_estimators=200, max_depth=16,
                                     min_samples_leaf=5, n_jobs=-1,
                                     class_weight="balanced_subsample",
                                     random_state=42)
    else:
        cat_idx = list(range(len(numeric), len(numeric) + len(categorical)))
        clf = HistGradientBoostingClassifier(
            max_iter=300, learning_rate=0.06, class_weight="balanced",
            categorical_features=cat_idx, random_state=42)
    return Pipeline([("pre", pre), ("clf", clf)])


def metrics(y, scores, threshold):
    pred = (scores >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
    return {"threshold": float(threshold),
            "precision": precision_score(y, pred, zero_division=0),
            "recall": recall_score(y, pred, zero_division=0),
            "f1": f1_score(y, pred, zero_division=0),
            "pr_auc": average_precision_score(y, scores),
            "roc_auc": roc_auc_score(y, scores),
            "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
            "alerts_per_10k": float(pred.mean() * 10000)}


def best_threshold(y, scores):
    cand = np.quantile(scores, np.linspace(0.90, 0.9999, 80))
    return max(cand, key=lambda t: f1_score(y, scores >= t, zero_division=0))


def fraud_part():
    df = add_features(pd.read_parquet(ROOT / "data/fraud_labeled.parquet"))
    train_full, valid, test = df[df.year <= 2017], df[df.year == 2018], df[df.year >= 2019]
    legit = train_full[train_full.is_fraud == 0].sample(n=600_000, random_state=42)
    train = pd.concat([train_full[train_full.is_fraud == 1], legit]).sample(frac=1, random_state=42)
    variants = {
        "full_hist_gb": ("hist_gb", []),
        "no_merchant_state": ("hist_gb", ["merchant_state"]),
        "no_mcc": ("hist_gb", ["mcc_description"]),
        "no_state_no_mcc": ("hist_gb", ["merchant_state", "mcc_description"]),
        "no_customer_snapshot": ("hist_gb", SNAPSHOT),
        "no_state_mcc_snapshot": ("hist_gb", ["merchant_state", "mcc_description"] + SNAPSHOT),
        "random_forest_full": ("random_forest", []),
    }
    rows, final_scores, final_threshold = [], None, None
    for name, (kind, drop) in variants.items():
        numeric = [c for c in NUMERIC if c not in drop]
        categorical = [c for c in CATEGORICAL if c not in drop]
        feats = numeric + categorical
        print(f"Training {name} ...", flush=True)
        model = build(kind, numeric, categorical)
        model.fit(train[feats], train["is_fraud"])
        v_scores = model.predict_proba(valid[feats])[:, 1]
        t_scores = model.predict_proba(test[feats])[:, 1]
        thr = best_threshold(valid["is_fraud"], v_scores)
        row = {"variant": name, "dropped": ",".join(drop) or "-",
               "valid_pr_auc": average_precision_score(valid["is_fraud"], v_scores)}
        row.update(metrics(test["is_fraud"], t_scores, thr))
        rows.append(row)
        print(name, {k: round(v, 4) if isinstance(v, float) else v for k, v in row.items()}, flush=True)
        if name == "no_customer_snapshot":
            final_scores, final_threshold = t_scores, thr
            # Threshold / cost table on 2019 (final no-snapshot model; review cost 1, missed fraud 50/200)
            trows = []
            for t in [0.10, 0.30, 0.50, 0.70, 0.90, 0.95, 0.98, float(thr), 0.995]:
                m = metrics(test["is_fraud"], t_scores, t)
                m["cost_missed50"] = m["fn"] * 50 + (m["fp"] + m["tp"])
                m["cost_missed200"] = m["fn"] * 200 + (m["fp"] + m["tp"])
                trows.append(m)
            pd.DataFrame(trows).to_csv(OUT / "threshold_cost_table.csv", index=False)
            # Calibration bins
            cal = pd.DataFrame({"y": test["is_fraud"].values, "score": t_scores})
            cal["bin"] = pd.qcut(cal["score"], 10, duplicates="drop")
            cal.groupby("bin", observed=True).agg(
                transactions=("y", "size"), fraud=("y", "sum"),
                mean_score=("score", "mean"), fraud_rate=("y", "mean")
            ).to_csv(OUT / "calibration_bins_2019.csv")
    pd.DataFrame(rows).to_csv(OUT / "fraud_ablation_results.csv", index=False)

    # Error analysis for the delivered no-snapshot model on 2019
    test = test.copy()
    test["score"] = final_scores
    test["pred"] = (test["score"] >= final_threshold).astype(int)
    test["outcome"] = np.select(
        [(test.is_fraud == 1) & (test.pred == 1), (test.is_fraud == 1) & (test.pred == 0),
         (test.is_fraud == 0) & (test.pred == 1)],
        ["caught_fraud", "missed_fraud", "false_alert"], default="correct_legit")
    for col in ["use_chip", "merchant_state", "mcc_description"]:
        test.groupby([col, "outcome"]).size().unstack(fill_value=0).to_csv(
            OUT / f"errors_by_{col}.csv")
    test.groupby("outcome").agg(transactions=("is_fraud", "size"),
                                avg_amount=("amount", "mean"),
                                avg_score=("score", "mean"),
                                avg_hour=("transaction_hour", "mean")
                                ).to_csv(OUT / "error_summary_2019.csv")
    seg_path = ROOT / "outputs/customer_segments.csv"
    if seg_path.exists() and "client_id" in test.columns:
        seg = pd.read_csv(seg_path)
        merged = test.merge(seg, on="client_id", how="left")
        merged.groupby(["cluster", "outcome"]).size().unstack(fill_value=0).to_csv(
            OUT / "errors_by_segment.csv")


def kmeans_part():
    features = ["txn_count", "total_spend", "avg_amount", "online_share",
                "chip_share", "night_share", "error_rate", "refund_rate",
                "distinct_mcc_count", "distinct_merchant_count", "cards_used",
                "recency_days"]
    log_feats = {"txn_count", "total_spend", "avg_amount", "distinct_mcc_count",
                 "distinct_merchant_count", "recency_days"}
    df = pd.read_parquet(ROOT / "data/customer_mart.parquet")
    X = df[features].copy()
    for c in log_feats:
        X[c] = np.log1p(X[c].clip(lower=0))
    X = X.fillna(X.median())
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)
    rows = []
    for k in range(2, 9):
        labels = KMeans(n_clusters=k, n_init=20, random_state=42).fit_predict(Xs)
        rows.append({"k": k, "silhouette": silhouette_score(Xs, labels)})
    sel = pd.DataFrame(rows)
    CHARTS.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(sel.k, sel.silhouette, marker="o")
    ax.set_xlabel("k"); ax.set_ylabel("Silhouette"); ax.set_title("K-Means silhouette by k")
    fig.tight_layout(); fig.savefig(CHARTS / "kmeans_silhouette.png", dpi=160); plt.close(fig)

    base = KMeans(n_clusters=4, n_init=20, random_state=42).fit_predict(Xs)
    df["cluster"] = base
    seed_ari = [adjusted_rand_score(base, KMeans(n_clusters=4, n_init=20,
                random_state=s).fit_predict(Xs)) for s in range(10)]
    rng = np.random.default_rng(42)
    boot_ari = []
    for _ in range(20):
        idx = rng.choice(len(Xs), size=int(0.8 * len(Xs)), replace=False)
        labels = KMeans(n_clusters=4, n_init=10, random_state=42).fit_predict(Xs[idx])
        boot_ari.append(adjusted_rand_score(base[idx], labels))
    stability = {"seed_ari_mean": float(np.mean(seed_ari)),
                 "seed_ari_min": float(np.min(seed_ari)),
                 "bootstrap80_ari_mean": float(np.mean(boot_ari)),
                 "bootstrap80_ari_min": float(np.min(boot_ari))}
    (OUT / "kmeans_stability.json").write_text(json.dumps(stability, indent=2))
    print("KMeans stability:", stability)
    demo_cols = [c for c in ["current_age", "yearly_income", "total_debt",
                             "credit_score", "num_credit_cards"] if c in df.columns]
    profile = df.groupby("cluster")[demo_cols].mean()
    profile["customers"] = df.groupby("cluster").size()
    if "gender" in df.columns:
        profile["female_share"] = df.assign(f=df.gender.astype(str).str.lower().str.startswith("f")).groupby("cluster")["f"].mean()
    profile.to_csv(OUT / "segment_demographic_profile.csv")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fraud_part()
    kmeans_part()
    print(f"Done. Outputs in {OUT}")


if __name__ == "__main__":
    main()

"""Final expert-review fixes, same temporal protocol throughout.

Train <=2017, threshold/calibration on 2018, test 2019. No random split.
1. Before/after snapshot removal with PR-AUC and Recall@k (alert budgets).
2. Separate ONLINE encoding in merchant_state from the Italy signal.
3. Isotonic calibration fitted on 2018 only, evaluated on 2019.
4. Clean k=2..6 comparison: silhouette, inertia, cluster sizes.
5. Saves final no-snapshot model, metrics.json and feature list.
Outputs under outputs/final_fixes/ plus outputs/fraud_model_final.joblib.
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import (average_precision_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score, silhouette_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/final_fixes"
NUMERIC = ["amount", "transaction_hour", "is_weekend", "is_refund",
           "current_age", "yearly_income", "total_debt", "credit_score",
           "num_credit_cards", "has_chip", "credit_limit",
           "amount_to_income", "amount_to_limit", "hour_sin", "hour_cos"]
CATEGORICAL = ["use_chip", "card_brand", "card_type", "mcc_description",
               "merchant_state", "age_group"]
SNAPSHOT = ["current_age", "yearly_income", "total_debt", "credit_score",
            "num_credit_cards", "age_group", "amount_to_income"]
final_num = [c for c in NUMERIC if c not in SNAPSHOT]
final_cat = [c for c in CATEGORICAL if c not in SNAPSHOT]
ALERT_BUDGETS = [500, 1000, 2000, 5000, 10000]


def add_features(df):
    df = df.copy()
    df["amount_to_income"] = df["amount"] / df["yearly_income"].replace(0, np.nan)
    df["amount_to_limit"] = df["amount"] / df["credit_limit"].replace(0, np.nan)
    df["hour_sin"] = np.sin(2 * np.pi * df["transaction_hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["transaction_hour"] / 24)
    for c in NUMERIC:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def build(numeric, categorical):
    pre = ColumnTransformer([
        ("num", SimpleImputer(strategy="median"), numeric),
        ("cat", OrdinalEncoder(handle_unknown="use_encoded_value",
                               unknown_value=-1), categorical)])
    cat_idx = list(range(len(numeric), len(numeric) + len(categorical)))
    return Pipeline([("pre", pre), ("clf", HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.06, class_weight="balanced",
        categorical_features=cat_idx, random_state=42))])


def recall_at_k(y, scores, k):
    order = np.argsort(-scores)[:k]
    return float(y.iloc[order].sum() / y.sum())


def evaluate(name, model, feats, train, valid, test):
    print(f"Training {name} ...", flush=True)
    model.fit(train[feats], train["is_fraud"])
    v = model.predict_proba(valid[feats])[:, 1]
    t = model.predict_proba(test[feats])[:, 1]
    cand = np.quantile(v, np.linspace(0.90, 0.9999, 80))
    thr = max(cand, key=lambda x: f1_score(valid["is_fraud"], v >= x, zero_division=0))
    pred = (t >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(test["is_fraud"], pred).ravel()
    row = {"variant": name, "features": ",".join(feats),
           "valid_pr_auc": average_precision_score(valid["is_fraud"], v),
           "threshold_2018": float(thr),
           "precision_2019": precision_score(test["is_fraud"], pred, zero_division=0),
           "recall_2019": recall_score(test["is_fraud"], pred, zero_division=0),
           "f1_2019": f1_score(test["is_fraud"], pred, zero_division=0),
           "pr_auc_2019": average_precision_score(test["is_fraud"], t),
           "roc_auc_2019": roc_auc_score(test["is_fraud"], t),
           "fp": int(fp), "fn": int(fn), "tp": int(tp)}
    for k in ALERT_BUDGETS:
        row[f"recall_at_{k}"] = recall_at_k(test["is_fraud"].reset_index(drop=True), t, k)
    print(name, {kk: round(vv, 4) if isinstance(vv, float) else vv
                 for kk, vv in row.items() if kk != "features"}, flush=True)
    return row, model, v, t, thr


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = add_features(pd.read_parquet(ROOT / "data/fraud_labeled.parquet"))
    print("merchant_state ONLINE rows:", int((df.merchant_state == "ONLINE").sum()))
    print("merchant_state Italy rows:", int((df.merchant_state == "Italy").sum()))
    train_full, valid, test = df[df.year <= 2017], df[df.year == 2018], df[df.year >= 2019]
    legit = train_full[train_full.is_fraud == 0].sample(n=600_000, random_state=42)
    train = pd.concat([train_full[train_full.is_fraud == 1], legit]).sample(frac=1, random_state=42)

    rows = []
    full_num, full_cat = NUMERIC, CATEGORICAL
    row, *_ = evaluate("before_with_snapshot", build(full_num, full_cat),
                       full_num + full_cat, train, valid, test)
    rows.append(row)

    final_num = [c for c in NUMERIC if c not in SNAPSHOT]
    final_cat = [c for c in CATEGORICAL if c not in SNAPSHOT]
    row, final_model, v_scores, t_scores, thr = evaluate(
        "after_no_snapshot_FINAL", build(final_num, final_cat),
        final_num + final_cat, train, valid, test)
    rows.append(row)

    # Separate ONLINE encoding from Italy signal (no-snapshot base)
    for name, transform in [
        ("online_as_missing_keep_italy",
         lambda d: d.assign(merchant_state=d.merchant_state.replace({"ONLINE": np.nan}))),
        ("italy_indicator_only",
         lambda d: d.assign(merchant_state=np.where(d.merchant_state == "Italy", "Italy", "other"))),
        ("no_merchant_state_at_all",
         lambda d: d.assign(merchant_state="other")),
    ]:
        tr, va, te = transform(train), transform(valid), transform(test)
        row, *_ = evaluate(name, build(final_num, final_cat),
                           final_num + final_cat, tr, va, te)
        rows.append(row)

    results = pd.DataFrame(rows)
    results.to_csv(OUT / "before_after_and_online_italy.csv", index=False)

    # Isotonic calibration on 2018 only, evaluated on 2019
    iso = IsotonicRegression(out_of_bounds="clip")
    iso.fit(v_scores, valid["is_fraud"])
    cal_test = iso.predict(t_scores)
    calibration = {
        "fitted_on": "2018 validation only",
        "brier_uncalibrated_2019": float(brier_score_loss(test["is_fraud"], t_scores)),
        "brier_isotonic_2019": float(brier_score_loss(test["is_fraud"], cal_test)),
        "mean_score_2019": float(t_scores.mean()),
        "mean_calibrated_2019": float(cal_test.mean()),
        "actual_fraud_rate_2019": float(test["is_fraud"].mean()),
    }
    (OUT / "calibration_isotonic_2018.json").write_text(json.dumps(calibration, indent=2))
    print("Calibration:", calibration)
    joblib.dump({"model": final_model, "isotonic": iso,
                 "threshold_2018": float(thr), "features": final_num + final_cat},
                ROOT / "outputs/fraud_model_final.joblib", compress=3)
    metrics = {"protocol": "train<=2017, threshold+calibration 2018, test 2019",
               "final_variant": "after_no_snapshot_FINAL",
               "features": final_num + final_cat,
               "removed_snapshot_features": SNAPSHOT,
               "results": results.drop(columns=["features"]).to_dict("records"),
               "calibration": calibration}
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2, default=float))
    (OUT / "feature_list.json").write_text(json.dumps(
        {"numeric": final_num, "categorical": final_cat,
         "removed_snapshot": SNAPSHOT}, indent=2))

    # Clean k comparison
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
    X = X.fillna(X.median())
    Xs = StandardScaler().fit_transform(X)
    krows = []
    for k in range(2, 7):
        km = KMeans(n_clusters=k, n_init=20, random_state=42)
        labels = km.fit_predict(Xs)
        sizes = pd.Series(labels).value_counts().sort_index()
        krows.append({"k": k, "inertia": km.inertia_,
                      "silhouette": silhouette_score(Xs, labels),
                      "cluster_sizes": ";".join(str(int(s)) for s in sizes),
                      "smallest_cluster": int(sizes.min())})
        print(krows[-1])
    pd.DataFrame(krows).to_csv(OUT / "k_comparison_2_to_6.csv", index=False)
    print(f"Done. Outputs in {OUT}")


if __name__ == "__main__":
    main()

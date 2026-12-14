# RETIRED: with-snapshot variant, not the delivered model. Final model: src/final_fix_analysis.py -> outputs/fraud_model_final.joblib
"""Fraud classification training from data/fraud_labeled.parquet.

Temporal split: train <= 2017, validate 2018 (threshold), test 2019.
Training uses all fraud rows plus a fixed legit sample for speed; validation
and test keep the real fraud prevalence. Outputs metrics + saved best model.
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix,
                             f1_score, precision_score, recall_score,
                             roc_auc_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
NUMERIC = ["amount", "transaction_hour", "is_weekend", "is_refund",
           "current_age", "yearly_income", "total_debt", "credit_score",
           "num_credit_cards", "has_chip", "credit_limit",
           "amount_to_income", "amount_to_limit", "hour_sin", "hour_cos"]
CATEGORICAL = ["use_chip", "card_brand", "card_type", "mcc_description",
               "merchant_state", "age_group"]
FEATURES = NUMERIC + CATEGORICAL
LEGIT_TRAIN_SAMPLE = 600_000


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["amount_to_income"] = df["amount"] / df["yearly_income"].replace(0, np.nan)
    df["amount_to_limit"] = df["amount"] / df["credit_limit"].replace(0, np.nan)
    df["hour_sin"] = np.sin(2 * np.pi * df["transaction_hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["transaction_hour"] / 24)
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in CATEGORICAL:
        df[col] = df[col].astype("object")
    return df


def build_model(kind: str) -> Pipeline:
    if kind == "logistic":
        pre = ColumnTransformer([
            ("num", Pipeline([("imp", SimpleImputer(strategy="median")),
                              ("sc", StandardScaler())]), NUMERIC),
            ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=1000),
             CATEGORICAL)])
        clf = LogisticRegression(class_weight="balanced", max_iter=1000)
    else:
        pre = ColumnTransformer([
            ("num", SimpleImputer(strategy="median"), NUMERIC),
            ("cat", OrdinalEncoder(handle_unknown="use_encoded_value",
                                   unknown_value=-1), CATEGORICAL)])
        cat_idx = list(range(len(NUMERIC), len(FEATURES)))
        clf = HistGradientBoostingClassifier(
            max_iter=300, learning_rate=0.06, class_weight="balanced",
            categorical_features=cat_idx, random_state=42)
    return Pipeline([("pre", pre), ("clf", clf)])


def evaluate(y_true, scores, threshold):
    pred = (scores >= threshold).astype(int)
    return {
        "threshold": float(threshold),
        "precision": precision_score(y_true, pred, zero_division=0),
        "recall": recall_score(y_true, pred, zero_division=0),
        "f1": f1_score(y_true, pred, zero_division=0),
        "pr_auc": average_precision_score(y_true, scores),
        "roc_auc": roc_auc_score(y_true, scores),
        "confusion_matrix": confusion_matrix(y_true, pred).tolist(),
        "alerts_per_10k": float(pred.mean() * 10_000),
    }


def main() -> None:
    df = add_features(pd.read_parquet(ROOT / "data/fraud_labeled.parquet"))
    train_full = df[df.year <= 2017]
    valid = df[df.year == 2018]
    test = df[df.year >= 2019]
    fraud_train = train_full[train_full.is_fraud == 1]
    legit_train = train_full[train_full.is_fraud == 0].sample(
        n=min(LEGIT_TRAIN_SAMPLE, (train_full.is_fraud == 0).sum()),
        random_state=42)
    train = pd.concat([fraud_train, legit_train]).sample(
        frac=1, random_state=42)
    print(f"train_sample={len(train):,} (fraud={len(fraud_train):,}) "
          f"valid={len(valid):,} test={len(test):,}")
    print(f"valid_fraud={int(valid.is_fraud.sum()):,} "
          f"test_fraud={int(test.is_fraud.sum()):,}")
    results, models = {}, {}
    for kind in ["logistic", "hist_gb"]:
        print(f"Training {kind} ...", flush=True)
        model = build_model(kind)
        model.fit(train[FEATURES], train["is_fraud"])
        valid_scores = model.predict_proba(valid[FEATURES])[:, 1]
        thresholds = np.quantile(valid_scores, np.linspace(0.90, 0.9999, 80))
        best = max(thresholds,
                   key=lambda t: f1_score(valid["is_fraud"],
                                          valid_scores >= t, zero_division=0))
        test_scores = model.predict_proba(test[FEATURES])[:, 1]
        results[kind] = evaluate(test["is_fraud"], test_scores, best)
        results[kind]["valid_pr_auc"] = float(
            average_precision_score(valid["is_fraud"], valid_scores))
        models[kind] = model
        print(kind, json.dumps(results[kind], indent=2), flush=True)
    best_kind = max(results, key=lambda k: results[k]["valid_pr_auc"])
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    (out / "fraud_metrics.json").write_text(
        json.dumps({"best_model": best_kind, "results": results}, indent=2),
        encoding="utf-8")
    joblib.dump(models[best_kind], out / "fraud_model.joblib", compress=3)
    print(f"Best model: {best_kind}. Saved metrics + model to {out}")


if __name__ == "__main__":
    main()

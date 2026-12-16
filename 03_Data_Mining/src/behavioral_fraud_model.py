# Note: prior-behaviour features are computed from labelled transactions only; unlabelled transactions are not in the training file.
"""Fraud model without planted location/category signals.

Builds strictly-prior customer behaviour features (expanding history shifted
by one transaction, so the current row never leaks into its own features),
then compares, under the same temporal protocol:
  1. no_state_no_mcc + behavioural features (HistGradientBoosting)
  2. behavioural + basic transaction features only
  3. Random Forest with proper one-hot encoding on full features
Outputs outputs/gap_fixes/behavioral_results.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (average_precision_score, confusion_matrix,
                             f1_score, precision_score, recall_score,
                             roc_auc_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/gap_fixes"
BASE_NUM = ["amount", "transaction_hour", "is_weekend", "is_refund",
            "has_chip", "credit_limit", "amount_to_limit", "hour_sin", "hour_cos"]
BASE_CAT = ["use_chip", "card_brand", "card_type"]
BEHAV = ["prior_txn_count", "prior_amount_mean", "prior_amount_std",
         "prior_amount_max", "amount_vs_prior_mean", "days_since_prev",
         "same_day_prior_count", "prior_online_share",
         "prior_merchant_count", "prior_mcc_count", "prior_state_count",
         "is_new_merchant", "is_new_mcc", "is_new_state"]


def add_behavioral(df):
    df = df.copy()
    df["full_date"] = pd.to_datetime(df["full_date"])
    df = df.sort_values(["client_id", "full_date", "transaction_hour",
                         "transaction_id"]).reset_index(drop=True)
    g = df.groupby("client_id", sort=False)
    amt = df["amount"].clip(lower=0)
    df["prior_txn_count"] = g.cumcount()
    df["prior_amount_mean"] = amt.groupby(df["client_id"]).transform(
        lambda s: s.shift().expanding().mean())
    df["prior_amount_std"] = amt.groupby(df["client_id"]).transform(
        lambda s: s.shift().expanding().std())
    df["prior_amount_max"] = amt.groupby(df["client_id"]).transform(
        lambda s: s.shift().expanding().max())
    df["amount_vs_prior_mean"] = df["amount"] / df["prior_amount_mean"].replace(0, np.nan)
    df["days_since_prev"] = g["full_date"].diff().dt.days
    df["same_day_prior_count"] = df.groupby(
        ["client_id", "full_date"], sort=False).cumcount()
    online = (df["use_chip"].astype(str).str.contains("Online")).astype(float)
    df["prior_online_share"] = online.groupby(df["client_id"]).transform(
        lambda s: s.shift().expanding().mean())
    for col, name in [("merchant_id", "merchant"), ("mcc", "mcc"),
                      ("merchant_state", "state")]:
        df[f"prior_{name}_count"] = df.groupby(
            ["client_id", col], sort=False).cumcount()
        df[f"is_new_{name}"] = (df[f"prior_{name}_count"] == 0).astype(int)
    return df


def evaluate(y, scores, thr):
    pred = (scores >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
    return {"threshold": float(thr),
            "precision": precision_score(y, pred, zero_division=0),
            "recall": recall_score(y, pred, zero_division=0),
            "f1": f1_score(y, pred, zero_division=0),
            "pr_auc": average_precision_score(y, scores),
            "roc_auc": roc_auc_score(y, scores),
            "fp": int(fp), "fn": int(fn), "tp": int(tp),
            "alerts_per_10k": float(pred.mean() * 10000)}


def run_variant(name, model, feats, train, valid, test):
    print(f"Training {name} ...", flush=True)
    model.fit(train[feats], train["is_fraud"])
    v = model.predict_proba(valid[feats])[:, 1]
    t = model.predict_proba(test[feats])[:, 1]
    cand = np.quantile(v, np.linspace(0.90, 0.9999, 80))
    thr = max(cand, key=lambda x: f1_score(valid["is_fraud"], v >= x, zero_division=0))
    row = {"variant": name,
           "valid_pr_auc": average_precision_score(valid["is_fraud"], v)}
    row.update(evaluate(test["is_fraud"], t, thr))
    print(name, {k: round(vv, 4) if isinstance(vv, float) else vv
                 for k, vv in row.items()}, flush=True)
    return row


def hist_gb(numeric, categorical):
    pre = ColumnTransformer([
        ("num", SimpleImputer(strategy="median"), numeric),
        ("cat", OrdinalEncoder(handle_unknown="use_encoded_value",
                               unknown_value=-1), categorical)])
    cat_idx = list(range(len(numeric), len(numeric) + len(categorical)))
    return Pipeline([("pre", pre), ("clf", HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.06, class_weight="balanced",
        categorical_features=cat_idx, random_state=42))])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(ROOT / "data/fraud_labeled.parquet")
    df["amount_to_limit"] = df["amount"] / df["credit_limit"].replace(0, np.nan)
    df["hour_sin"] = np.sin(2 * np.pi * df["transaction_hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["transaction_hour"] / 24)
    print("Building prior-behaviour features ...", flush=True)
    df = add_behavioral(df)
    train_full, valid, test = df[df.year <= 2017], df[df.year == 2018], df[df.year >= 2019]
    legit = train_full[train_full.is_fraud == 0].sample(n=600_000, random_state=42)
    train = pd.concat([train_full[train_full.is_fraud == 1], legit]).sample(frac=1, random_state=42)
    rows = []
    rows.append(run_variant(
        "no_state_mcc_plus_behavioral",
        hist_gb(BASE_NUM + BEHAV, BASE_CAT),
        BASE_NUM + BEHAV + BASE_CAT, train, valid, test))
    rows.append(run_variant(
        "behavioral_plus_basic_only",
        hist_gb(["amount", "transaction_hour"] + BEHAV, ["use_chip"]),
        ["amount", "transaction_hour"] + BEHAV + ["use_chip"],
        train, valid, test))
    full_num = BASE_NUM + ["current_age", "yearly_income", "total_debt",
                           "credit_score", "num_credit_cards"]
    full_cat = BASE_CAT + ["mcc_description", "merchant_state", "age_group"]
    rf_pre = ColumnTransformer([
        ("num", SimpleImputer(strategy="median"), full_num),
        ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=1000), full_cat)])
    rf = Pipeline([("pre", rf_pre), ("clf", RandomForestClassifier(
        n_estimators=200, max_depth=16, min_samples_leaf=5, n_jobs=-1,
        class_weight="balanced_subsample", random_state=42))])
    rows.append(run_variant("random_forest_onehot_full", rf,
                            full_num + full_cat, train, valid, test))
    pd.DataFrame(rows).to_csv(OUT / "behavioral_results.csv", index=False)
    print(f"Done. Saved {OUT / 'behavioral_results.csv'}")


if __name__ == "__main__":
    main()

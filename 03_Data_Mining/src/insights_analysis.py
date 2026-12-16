"""EDA insights + final-model feature importance + segment fraud link.

Reads data/fraud_labeled.parquet, outputs/customer_segments.csv and
outputs/fraud_model_final.joblib. Writes CSV/JSON tables to outputs/insights/
and PNG charts to reports/charts/.
"""
import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, precision_recall_curve

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "insights"
CHARTS = ROOT / "reports" / "charts"
NUMERIC = ["amount", "transaction_hour", "is_weekend", "is_refund",
           "has_chip", "credit_limit", "amount_to_limit", "hour_sin", "hour_cos"]
CATEGORICAL = ["use_chip", "card_brand", "card_type", "mcc_description",
               "merchant_state"]
FEATURES = NUMERIC + CATEGORICAL


def add_features(df):
    df = df.copy()
    df["amount_to_limit"] = df["amount"] / df["credit_limit"].replace(0, np.nan)
    df["hour_sin"] = np.sin(2 * np.pi * df["transaction_hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["transaction_hour"] / 24)
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in CATEGORICAL:
        df[col] = df[col].astype("object")
    return df


def agg(df, col, min_n=1):
    g = df.groupby(col, dropna=False).agg(
        transactions=("is_fraud", "size"), fraud=("is_fraud", "sum"),
        avg_amount=("amount", "mean")).reset_index()
    g["fraud_rate_pct"] = 100 * g["fraud"] / g["transactions"]
    g["fraud_share_pct"] = 100 * g["fraud"] / g["fraud"].sum()
    return g[g.transactions >= min_n].sort_values(
        "fraud_rate_pct", ascending=False)


def bar(df, x, y, title, fname):
    plt.figure(figsize=(9, 4.5))
    plt.bar(df[x].astype(str), df[y])
    plt.title(title); plt.ylabel(y); plt.xticks(rotation=35, ha="right")
    plt.tight_layout(); plt.savefig(CHARTS / fname, dpi=160); plt.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    CHARTS.mkdir(parents=True, exist_ok=True)
    df = add_features(pd.read_parquet(ROOT / "data/fraud_labeled.parquet"))
    summary = {
        "labeled_transactions": int(len(df)),
        "fraud": int(df.is_fraud.sum()),
        "fraud_rate_pct": float(100 * df.is_fraud.mean()),
        "years": [int(df.year.min()), int(df.year.max())],
    }
    tables = {
        "fraud_by_year": agg(df, "year").sort_values("year"),
        "fraud_by_channel": agg(df, "use_chip"),
        "fraud_by_state_min1000": agg(df, "merchant_state", 1000),
        "fraud_by_mcc_min1000": agg(df, "mcc_description", 1000),
        "fraud_by_hour": agg(df, "transaction_hour").sort_values("transaction_hour"),
        "fraud_by_card_type": agg(df, "card_type"),
    }
    for name, table in tables.items():
        table.to_csv(OUT / f"{name}.csv", index=False)
        print(name); print(table.head(10).to_string(index=False))
    bar(tables["fraud_by_year"], "year", "fraud_rate_pct",
        "Fraud rate by year (%)", "fraud_rate_by_year.png")
    bar(tables["fraud_by_channel"], "use_chip", "fraud_rate_pct",
        "Fraud rate by channel (%)", "fraud_rate_by_channel.png")
    bar(tables["fraud_by_hour"], "transaction_hour", "fraud_rate_pct",
        "Fraud rate by hour (%)", "fraud_rate_by_hour.png")

    bundle = joblib.load(ROOT / "outputs/fraud_model_final.joblib")
    model = bundle["model"] if isinstance(bundle, dict) else bundle
    feats = list(bundle.get("features", FEATURES)) if isinstance(bundle, dict) else FEATURES
    test = df[df.year >= 2019].copy()
    test["fraud_score"] = model.predict_proba(test[feats])[:, 1]
    ap_2019 = average_precision_score(test.is_fraud, test.fraud_score)
    precision, recall, _ = precision_recall_curve(test.is_fraud, test.fraud_score)
    plt.figure(figsize=(7, 5))
    plt.plot(recall, precision)
    plt.xlabel("Recall"); plt.ylabel("Precision")
    plt.title(f"Precision-Recall 2019 Final Model (AP={ap_2019:.3f})")
    plt.tight_layout(); plt.savefig(CHARTS / "pr_curve_2019.png", dpi=160)
    plt.close()

    segments = pd.read_csv(ROOT / "outputs/customer_segments.csv")
    linked = test.merge(segments, on="client_id", how="left")
    seg = linked.groupby("cluster").agg(
        transactions=("is_fraud", "size"), fraud=("is_fraud", "sum"),
        avg_fraud_score=("fraud_score", "mean"),
        customers=("client_id", "nunique")).reset_index()
    seg["fraud_rate_pct"] = 100 * seg.fraud / seg.transactions
    seg.to_csv(OUT / "fraud_by_segment_2019.csv", index=False)
    print("fraud_by_segment_2019"); print(seg.to_string(index=False))
    bar(seg, "cluster", "fraud_rate_pct",
        "2019 fraud rate by customer segment (%)", "fraud_rate_by_segment.png")

    sample = pd.concat([
        test[test.is_fraud == 1],
        test[test.is_fraud == 0].sample(n=100_000, random_state=42)])
    print("Permutation importance (2019 sample, final no-snapshot model) ...", flush=True)
    perm = permutation_importance(
        model, sample[feats], sample.is_fraud,
        scoring="average_precision", n_repeats=3, random_state=42, n_jobs=2)
    imp = pd.DataFrame({"feature": feats,
                        "importance_mean": perm.importances_mean,
                        "importance_std": perm.importances_std}).sort_values(
        "importance_mean", ascending=False)
    imp.to_csv(OUT / "permutation_importance.csv", index=False)
    print(imp.to_string(index=False))
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2),
                                      encoding="utf-8")
    print(f"Saved insights to {OUT} and charts to {CHARTS}")


if __name__ == "__main__":
    main()

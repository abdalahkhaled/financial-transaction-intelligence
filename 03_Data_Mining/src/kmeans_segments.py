"""K-Means customer segmentation from data/customer_mart.parquet.

Outputs:
    outputs/customer_segments.csv   client_id + cluster (handoff to BI)
    outputs/segment_profile.csv     per-cluster averages for naming/report
    outputs/k_selection.csv         inertia + silhouette for k = 2..8
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
FEATURES = [
    "txn_count", "total_spend", "avg_amount", "online_share", "chip_share",
    "night_share", "error_rate", "refund_rate", "distinct_mcc_count",
    "distinct_merchant_count", "cards_used", "recency_days",
]
LOG_FEATURES = {"txn_count", "total_spend", "avg_amount",
                "distinct_mcc_count", "distinct_merchant_count", "recency_days"}


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    X = df[FEATURES].copy()
    for col in LOG_FEATURES:
        X[col] = np.log1p(X[col].clip(lower=0))
    return X.fillna(X.median())


def main() -> None:
    df = pd.read_parquet(ROOT / "data/customer_mart.parquet")
    X = prepare(df)
    rows = []
    for k in range(2, 9):
        model = Pipeline([("scale", StandardScaler()),
                          ("km", KMeans(n_clusters=k, n_init=20, random_state=42))])
        labels = model.fit_predict(X)
        X_scaled = model.named_steps["scale"].transform(X)
        rows.append({"k": k,
                     "inertia": model.named_steps["km"].inertia_,
                     "silhouette": silhouette_score(X_scaled, labels)})
        print(rows[-1])
    selection = pd.DataFrame(rows)
    # Prefer an interpretable k: best silhouette among k in 3..6.
    best_k = int(selection[selection.k.between(3, 6)]
                 .sort_values("silhouette", ascending=False).iloc[0]["k"])
    final = Pipeline([("scale", StandardScaler()),
                      ("km", KMeans(n_clusters=best_k, n_init=20, random_state=42))])
    df["cluster"] = final.fit_predict(X)
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    selection.to_csv(out / "k_selection.csv", index=False)
    df[["client_id", "cluster"]].to_csv(out / "customer_segments.csv", index=False)
    profile = df.groupby("cluster")[FEATURES + ["labeled_fraud_rate"]].mean()
    profile["customers"] = df.groupby("cluster").size()
    profile.to_csv(out / "segment_profile.csv")
    print(f"Chosen k={best_k}. Segments saved to {out}")


if __name__ == "__main__":
    main()

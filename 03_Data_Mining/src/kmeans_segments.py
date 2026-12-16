"""K-Means customer segmentation from data/customer_mart.parquet.

Outputs:
    outputs/customer_segments.csv               1,219 active customers (client_id + cluster)
    outputs/customer_segments_complete_2000.csv all 2,000 cardholders (active clusters + inactive)
    outputs/segment_profile.csv                 per-cluster averages for naming/report
    outputs/k_selection.csv                     inertia + silhouette for k = 2..8
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
FEATURES = [
    "txn_count", "total_spend", "avg_amount", "online_share", "chip_share",
    "night_share", "error_rate", "refund_rate", "distinct_mcc_count",
    "distinct_merchant_count", "cards_used", "recency_days",
]
LOG_FEATURES = {"txn_count", "total_spend", "avg_amount",
                "distinct_mcc_count", "distinct_merchant_count", "recency_days"}


def infer_segment_names(profile: pd.DataFrame) -> dict[int, str]:
    """Assign semantic business labels deterministically by cluster centroid signature."""
    remaining = set(profile.index.astype(int))
    names: dict[int, str] = {}
    dormant = int(profile.loc[sorted(remaining), "recency_days"].idxmax())
    names[dormant] = "Dormant formerly active"
    remaining.remove(dormant)
    digital = int(profile.loc[sorted(remaining), "online_share"].idxmax())
    names[digital] = "Digital-first power users"
    remaining.remove(digital)
    core = int(profile.loc[sorted(remaining), "total_spend"].idxmax())
    names[core] = "Core active high-spend"
    remaining.remove(core)
    for cid in sorted(remaining):
        names[int(cid)] = "Moderate chip-leaning"
    return names


def load_all_client_ids(existing_complete_path: Path, active_ids: pd.Series) -> list[int] | None:
    try:
        from extract_data import engine
        dim = pd.read_sql("SELECT client_id FROM gold.Dim_Customer WITH (NOLOCK)", engine())
        return dim["client_id"].astype(int).tolist()
    except Exception:
        if existing_complete_path.is_file():
            prev = pd.read_csv(existing_complete_path)
            ids = prev["client_id"].astype(str).str.lstrip("\ufeff").astype(int).tolist()
            if len(ids) >= len(active_ids):
                return ids
    return None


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
    df[["client_id", "cluster"]].to_csv(out / "customer_segments.csv", index=False, encoding="utf-8")
    profile = df.groupby("cluster")[FEATURES + ["labeled_fraud_rate"]].mean()
    profile["customers"] = df.groupby("cluster").size()
    profile.to_csv(out / "segment_profile.csv", encoding="utf-8")

    complete_path = out / "customer_segments_complete_2000.csv"
    all_ids = load_all_client_ids(complete_path, df["client_id"])
    if all_ids is not None:
        seg_names = infer_segment_names(profile)
        active = df[["client_id", "cluster"]].copy()
        active["client_id"] = active["client_id"].astype(int)
        active["segment_name"] = active["cluster"].map(seg_names)
        active["cluster"] = active["cluster"].astype(str)
        active_set = set(active["client_id"])
        inactive_ids = [cid for cid in all_ids if cid not in active_set]
        inactive = pd.DataFrame({
            "client_id": inactive_ids,
            "cluster": "inactive",
            "segment_name": "Inactive - no transactions",
        })
        pd.concat([active, inactive], ignore_index=True).to_csv(
            complete_path, index=False, encoding="utf-8"
        )
    print(f"Chosen k={best_k}. Segments saved to {out}")


if __name__ == "__main__":
    main()

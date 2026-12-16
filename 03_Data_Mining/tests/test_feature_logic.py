"""Unit & artifact integrity tests for Stage 5 Data Mining (no SQL Server required).

Run: python -m pytest tests/ -q   (or: python tests/test_feature_logic.py)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from final_fix_analysis import add_features, build, final_cat, final_num  # noqa: E402
from kmeans_segments import FEATURES as KM_FEATURES, prepare as km_prepare  # noqa: E402


def sample(n=200):
    rng = np.random.default_rng(0)
    return pd.DataFrame({
        "amount": rng.uniform(1, 500, n),
        "transaction_hour": rng.integers(0, 24, n),
        "is_weekend": rng.integers(0, 2, n),
        "is_refund": 0,
        "current_age": rng.integers(20, 80, n),
        "yearly_income": rng.uniform(20000, 120000, n),
        "total_debt": rng.uniform(0, 50000, n),
        "credit_score": rng.integers(550, 850, n),
        "num_credit_cards": rng.integers(1, 6, n),
        "has_chip": 1,
        "credit_limit": rng.uniform(1000, 20000, n),
        "use_chip": rng.choice(["Chip Transaction", "Online Transaction"], n),
        "card_brand": "Visa",
        "card_type": "Credit",
        "mcc_description": "Grocery Stores, Supermarkets",
        "merchant_state": rng.choice(["CA", "NY", "ONLINE"], n),
        "age_group": "35-44",
        "is_fraud": rng.integers(0, 2, n),
    })


def test_add_features_creates_final_model_features():
    feats = final_num + final_cat
    df = add_features(sample())
    for col in feats:
        assert col in df.columns, f"Missing feature: {col}"
    assert df["hour_sin"].between(-1, 1).all()
    assert df["hour_cos"].between(-1, 1).all()
    assert df["amount_to_limit"].notna().all()


def test_final_model_trains_and_scores():
    feats = final_num + final_cat
    df = add_features(sample(400))
    model = build(final_num, final_cat)
    model.fit(df[feats], df["is_fraud"])
    scores = model.predict_proba(df[feats])[:, 1]
    assert len(scores) == len(df)
    assert ((scores >= 0) & (scores <= 1)).all()


def test_final_model_has_no_snapshot_features():
    snapshot = {
        "current_age", "yearly_income", "total_debt", "credit_score",
        "num_credit_cards", "age_group", "amount_to_income",
    }
    assert not snapshot.intersection(final_num + final_cat)


def test_kmeans_prepare_transforms_log_columns():
    rng = np.random.default_rng(1)
    df = pd.DataFrame({c: rng.uniform(0, 100, 50) for c in KM_FEATURES})
    X = km_prepare(df)
    assert list(X.columns) == KM_FEATURES
    assert np.isfinite(X.values).all()


def test_delivered_outputs_consistency():
    seg_path = ROOT / "outputs/customer_segments_complete_2000.csv"
    raw = seg_path.read_text(encoding="utf-8")
    assert "\ufeff" not in raw, "Unexpected UTF-8 BOM found in customer_segments_complete_2000.csv"
    seg = pd.read_csv(seg_path)
    assert len(seg) == 2000
    assert seg["client_id"].nunique() == 2000
    assert pd.api.types.is_integer_dtype(seg["client_id"])

    metrics_path = ROOT / "outputs/final_fixes/metrics.json"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    assert metrics["final_variant"] == "after_no_snapshot_FINAL"
    assert metrics["features"] == final_num + final_cat

    final_row = next(r for r in metrics["results"] if r["variant"] == metrics["final_variant"])
    imp = pd.read_csv(ROOT / "outputs/insights/permutation_importance.csv")
    assert set(imp["feature"]) == set(final_num + final_cat), "Permutation importance features mismatch delivered model"

    cost = pd.read_csv(ROOT / "outputs/gap_fixes/threshold_cost_table.csv")
    assert np.isclose(cost["pr_auc"].iloc[0], final_row["pr_auc_2019"], atol=1e-6), "Threshold table does not match final model PR-AUC"


if __name__ == "__main__":
    test_add_features_creates_final_model_features()
    test_final_model_trains_and_scores()
    test_final_model_has_no_snapshot_features()
    test_kmeans_prepare_transforms_log_columns()
    test_delivered_outputs_consistency()
    print("All tests passed")

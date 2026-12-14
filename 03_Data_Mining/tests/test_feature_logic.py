"""Smoke tests for feature engineering (no database or data files needed).

Run: python -m pytest tests/ -q   (or: python tests/test_feature_logic.py)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fraud_model import FEATURES, add_features, build_model  # noqa: E402


def sample(n=200):
    rng = np.random.default_rng(0)
    return pd.DataFrame({
        "amount": rng.uniform(1, 500, n),
        "transaction_hour": rng.integers(0, 24, n),
        "is_weekend": rng.integers(0, 2, n), "is_refund": 0,
        "current_age": rng.integers(20, 80, n),
        "yearly_income": rng.uniform(20000, 120000, n),
        "total_debt": rng.uniform(0, 50000, n),
        "credit_score": rng.integers(550, 850, n),
        "num_credit_cards": rng.integers(1, 6, n), "has_chip": 1,
        "credit_limit": rng.uniform(1000, 20000, n),
        "use_chip": rng.choice(["Chip Transaction", "Online Transaction"], n),
        "card_brand": "Visa", "card_type": "Credit",
        "mcc_description": "Grocery Stores, Supermarkets",
        "merchant_state": rng.choice(["CA", "NY", "ONLINE"], n),
        "age_group": "35-44",
        "is_fraud": rng.integers(0, 2, n),
    })


def test_add_features_creates_all_model_features():
    df = add_features(sample())
    for col in FEATURES:
        assert col in df.columns, col
    assert df["hour_sin"].between(-1, 1).all()
    assert df["amount_to_limit"].notna().all()


def test_model_trains_and_scores():
    df = add_features(sample(400))
    model = build_model("hist_gb")
    model.fit(df[FEATURES], df["is_fraud"])
    scores = model.predict_proba(df[FEATURES])[:, 1]
    assert len(scores) == len(df)
    assert ((scores >= 0) & (scores <= 1)).all()
def test_final_model_has_no_snapshot_features():
    snapshot = {"current_age", "yearly_income", "total_debt", "credit_score", "num_credit_cards", "age_group", "amount_to_income"}
    from final_fix_analysis import final_num, final_cat
    assert not snapshot.intersection(final_num + final_cat)

if __name__ == "__main__":
    test_add_features_creates_all_model_features()
    test_model_trains_and_scores()
    test_final_model_has_no_snapshot_features()
    print("All tests passed")

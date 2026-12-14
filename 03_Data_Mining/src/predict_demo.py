"""Live-demo scorer using the FINAL no-snapshot model bundle.

Loads outputs/fraud_model_final.joblib (model + isotonic calibrator fitted
on 2018 only + feature list). Prints fraud risk score, calibrated
probability (calibration fitted on 2018), and alert decision at the 0.95
operating threshold from cost analysis.
Usage: python src/predict_demo.py
"""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = [
    {"label": "Online computers, Italy, 02:00",
     "amount": 2400.0, "transaction_hour": 2, "is_weekend": 0, "is_refund": 0,
     "has_chip": 1, "credit_limit": 3000,
     "use_chip": "Online Transaction", "card_brand": "Visa",
     "card_type": "Credit",
     "mcc_description": "Computers, Computer Peripheral Equipment",
     "merchant_state": "Italy"},
    {"label": "Chip grocery, CA, 12:00",
     "amount": 42.0, "transaction_hour": 12, "is_weekend": 0, "is_refund": 0,
     "has_chip": 1, "credit_limit": 12000,
     "use_chip": "Chip Transaction", "card_brand": "Mastercard",
     "card_type": "Credit",
     "mcc_description": "Grocery Stores, Supermarkets",
     "merchant_state": "CA"},
]


def main():
    bundle = joblib.load(ROOT / "outputs/fraud_model_final.joblib")
    model, iso, features = bundle["model"], bundle["isotonic"], bundle["features"]
    threshold = 0.95  # operating threshold from cost analysis (report 4.2)
    df = pd.DataFrame(EXAMPLES)
    df["amount_to_limit"] = df["amount"] / df["credit_limit"]
    df["hour_sin"] = np.sin(2 * np.pi * df["transaction_hour"] / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df["transaction_hour"] / 24)
    scores = model.predict_proba(df[features])[:, 1]
    probs = iso.predict(scores)
    for label, score, prob in zip(df["label"], scores, probs):
        decision = "ALERT - review" if score >= threshold else "allow"
        print(f"{label}: fraud risk score {score:.3f}, "
              f"calibrated probability {prob:.3f} "
              f"(isotonic calibration fitted on 2018) -> {decision} "
              f"(alert threshold {threshold:.2f} applies to the raw risk score, not the calibrated probability; "
              f"validation F1 threshold {bundle['threshold_2018']:.3f})")


if __name__ == "__main__":
    main()

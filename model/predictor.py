"""Inference helpers for the scikit-learn mortality classifier."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import pandas as pd

MODEL_PATH = Path(__file__).with_name("death_risk_model_sklearn.joblib")
FEATURES = [
    "age", "gender", "glucose", "cholesterol", "height", "weight",
    "systolic", "diastolic", "exercise_days", "smoker", "bmi",
    "pulse_pressure",
]

if not MODEL_PATH.is_file():
    raise FileNotFoundError(
        f"Scikit-learn model not found at {MODEL_PATH}. "
        "Run `python -m model.train_model` from the project root."
    )

model = joblib.load(MODEL_PATH)


def predict_risks(data: pd.DataFrame) -> list[float]:
    missing = [feature for feature in FEATURES if feature not in data.columns]
    if missing:
        raise ValueError(f"Missing model features: {missing}")
    probabilities = model.predict_proba(data.loc[:, FEATURES])[:, 1]
    return [float(value) for value in probabilities]


def predict_risk(data: dict[str, Any]) -> float:
    return predict_risks(pd.DataFrame([data]))[0]

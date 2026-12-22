"""Train the scikit-learn mortality classifier from the prepared NHANES cohort.

The target is the observed linked-mortality status (died), not a fixed-horizon
clinical event. Different follow-up durations make this a research baseline only.
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    classification_report,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).resolve().parents[1]
PREPARED_DATA_FILE = ROOT / "data" / "processed" / "nhanes_web_inputs_mortality_2007_2018.csv"
REFERENCE_DATA_FILE = ROOT / "data" / "nhanes_reference_scores.csv"
DATA_FILE = PREPARED_DATA_FILE if PREPARED_DATA_FILE.exists() else REFERENCE_DATA_FILE
MODEL_FILE = ROOT / "model" / "death_risk_model_sklearn.joblib"
METRICS_FILE = ROOT / "model" / "model_evaluation.json"

NUMERIC_FEATURES = [
    "age", "glucose", "cholesterol", "height", "weight", "systolic",
    "diastolic", "exercise_days", "bmi", "pulse_pressure",
]
CATEGORICAL_FEATURES = ["gender", "smoker"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def build_pipeline() -> Pipeline:
    preprocessing = ColumnTransformer(
        transformers=[
            ("numeric", "passthrough", NUMERIC_FEATURES),
            ("categorical", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ],
        remainder="drop",
    )
    classifier = RandomForestClassifier(
        n_estimators=400,
        max_features="sqrt",
        min_samples_leaf=8,
        class_weight=None,
        random_state=42,
        n_jobs=-1,
    )
    return Pipeline([
        ("preprocessing", preprocessing),
        ("classifier", classifier),
    ])


def run() -> dict:
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Training data not found at {DATA_FILE}. "
            "Run data/prepare_nhanes.py first, or provide data/nhanes_reference_scores.csv."
        )

    cohort = pd.read_csv(DATA_FILE)
    required = FEATURES + ["died"]
    missing = sorted(set(required) - set(cohort.columns))
    if missing:
        raise ValueError(f"Training data is missing columns: {missing}")

    cohort = cohort[required].dropna().copy()
    X = cohort[FEATURES]
    y = cohort["died"].astype(int)
    if y.nunique() != 2:
        raise ValueError("The mortality target must contain both classes.")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    model = build_pipeline()
    model.fit(X_train, y_train)

    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = model.predict(X_test)
    metrics = {
        "model": "sklearn.ensemble.RandomForestClassifier",
        "rows": int(len(cohort)),
        "training_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "positive_rate": float(y.mean()),
        "roc_auc": float(roc_auc_score(y_test, probabilities)),
        "average_precision": float(average_precision_score(y_test, probabilities)),
        "accuracy": float(accuracy_score(y_test, predictions)),
        "balanced_accuracy": float(balanced_accuracy_score(y_test, predictions)),
        "classification_report": classification_report(
            y_test, predictions, output_dict=True, zero_division=0
        ),
        "target_note": (
            "Observed linked-mortality status with variable follow-up duration; "
            "not a fixed-horizon outcome and not clinically validated."
        ),
    }

    model.fit(X, y)
    joblib.dump(model, MODEL_FILE, compress=3)
    METRICS_FILE.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

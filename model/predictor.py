from pathlib import Path

import joblib
import pandas as pd

model = joblib.load(Path(__file__).with_name("death_risk_model.pkl"))

FEATURES = [
    "age",
    "gender",
    "glucose",
    "cholesterol",
    "height",
    "weight",
    "systolic",
    "diastolic",
    "exercise_days",
    "smoker",
    "bmi",
    "pulse_pressure"
]

def predict_risk(data):
    df = pd.DataFrame([data])

    df = df[FEATURES]

    df["gender"] = df["gender"].astype("category")
    df["smoker"] = df["smoker"].astype("category")

    score = model.predict_proba(df)[0, 1]

    return score
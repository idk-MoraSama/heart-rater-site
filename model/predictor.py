from pathlib import Path

import joblib
import pandas as pd
from pandas import DataFrame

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

def predict_risks(data: DataFrame) -> list[float]:
    features = data.loc[:, FEATURES].copy()
    features["gender"] = features["gender"].astype("category")
    features["smoker"] = features["smoker"].astype("category")
    return model.predict_proba(features)[:, 1].tolist()


def predict_risk(data: dict) -> float:
    return predict_risks(pd.DataFrame([data]))[0]
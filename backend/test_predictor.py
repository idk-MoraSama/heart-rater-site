import unittest
from pathlib import Path

import joblib
import pandas as pd

from model.predictor import FEATURES, predict_risks


class PortablePredictorTests(unittest.TestCase):
    def test_portable_predictor_matches_original_lightgbm_model(self):
        source_model = joblib.load(
            Path(__file__).resolve().parents[1]
            / "model"
            / "death_risk_model.pkl"
        )
        profiles = pd.DataFrame([
            {
                "age": 35, "gender": "Female", "glucose": 90,
                "cholesterol": 180, "height": 170, "weight": 70,
                "systolic": 120, "diastolic": 80, "exercise_days": 3,
                "smoker": "Non-smoker", "bmi": 70 / (1.7 ** 2),
                "pulse_pressure": 40,
            },
            {
                "age": 64, "gender": "Male", "glucose": 155,
                "cholesterol": 235, "height": 178, "weight": 91,
                "systolic": 145, "diastolic": 92, "exercise_days": 1,
                "smoker": "Smoker", "bmi": 91 / (1.78 ** 2),
                "pulse_pressure": 53,
            },
            {
                "age": 42, "gender": "Other", "glucose": 99,
                "cholesterol": 199, "height": 163, "weight": 62,
                "systolic": 118, "diastolic": 76, "exercise_days": 5,
                "smoker": "Non-smoker", "bmi": 62 / (1.63 ** 2),
                "pulse_pressure": 42,
            },
        ])
        expected_features = profiles.loc[:, FEATURES].copy()
        expected_features["gender"] = expected_features["gender"].astype("category")
        expected_features["smoker"] = expected_features["smoker"].astype("category")
        expected = source_model.predict_proba(expected_features)[:, 1]

        actual = predict_risks(profiles)

        for portable_score, original_score in zip(actual, expected):
            self.assertAlmostEqual(portable_score, original_score, places=12)


if __name__ == "__main__":
    unittest.main()

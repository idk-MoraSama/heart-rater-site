import unittest

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline

from model.predictor import FEATURES, model, predict_risks


class ScikitLearnPredictorTests(unittest.TestCase):
    def test_risk_model_is_a_scikit_learn_pipeline(self):
        self.assertIsInstance(model, Pipeline)
        self.assertIsInstance(model.named_steps["classifier"], RandomForestClassifier)

    def test_predictor_returns_finite_probabilities(self):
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
        actual = predict_risks(profiles)
        self.assertEqual(len(actual), 3)
        self.assertTrue(all(0.0 <= value <= 1.0 for value in actual))

    def test_missing_feature_is_reported(self):
        with self.assertRaisesRegex(ValueError, "Missing model features"):
            predict_risks(pd.DataFrame([{"age": 35}]))


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd
from sklearn.neighbors import KNeighborsClassifier

from backend.main import (
    ProfileInput,
    RECOMMENDATION_RETRIEVER,
    build_results,
)
from model.recommendation_retriever import RecommendationRetriever


class RecommendationResultsTests(unittest.TestCase):
    def setUp(self):
        self.profile = ProfileInput(
            age=35,
            gender="Female",
            familyHistory="No",
            glucose=90,
            cholesterol=180,
            height=170,
            weight=70,
            systolic=120,
            diastolic=80,
            exerciseDays=3,
            smoker="Non-smoker",
        )

    def test_build_results_include_knn_recommendations(self):
        bmi = self.profile.weight / ((self.profile.height / 100) ** 2)
        retriever_result = RECOMMENDATION_RETRIEVER.find_nearest({
            "age": self.profile.age,
            "gender": self.profile.gender,
            "glucose": self.profile.glucose,
            "cholesterol": self.profile.cholesterol,
            "height": self.profile.height,
            "weight": self.profile.weight,
            "systolic": self.profile.systolic,
            "diastolic": self.profile.diastolic,
            "exercise_days": self.profile.exerciseDays,
            "smoker": self.profile.smoker,
            "bmi": bmi,
            "pulse_pressure": self.profile.systolic - self.profile.diastolic,
        })

        results = build_results(self.profile)

        self.assertTrue(retriever_result["recommendations"])
        self.assertEqual(results["recommendations"], retriever_result["recommendations"])
        self.assertNotIn("possibleConditions", results)

    def test_fitted_knn_predicts_recommendations_and_returns_neighbors(self):
        base_profile = {
            "age": 20,
            "gender": "Female",
            "glucose": 80,
            "cholesterol": 150,
            "height": 160,
            "weight": 55,
            "systolic": 110,
            "diastolic": 70,
            "exercise_days": 3,
            "smoker": "Non-smoker",
            "bmi": 21.48,
            "pulse_pressure": 40,
        }
        records = []
        labels = []
        for index in range(5):
            record = base_profile.copy()
            record.update({
                "source_row_idx": 100 + index,
                "age": base_profile["age"] + index * 10,
                "glucose": base_profile["glucose"] + index * 5,
                "cholesterol": base_profile["cholesterol"] + index * 10,
                "height": base_profile["height"] + index * 2,
                "weight": base_profile["weight"] + index * 3,
                "systolic": base_profile["systolic"] + index * 5,
                "diastolic": base_profile["diastolic"] + index * 2,
                "exercise_days": index,
                "bmi": base_profile["bmi"] + index,
                "pulse_pressure": 40 + index * 3,
            })
            label = json.dumps({f"Label {index}": f"Recommendation {index}"})
            record["conditions_json"] = label
            records.append(record)
            labels.append(label)

        with tempfile.TemporaryDirectory() as temporary_directory:
            csv_path = Path(temporary_directory) / "recommendations.csv"
            pd.DataFrame(records).to_csv(csv_path, index=False)
            retriever = RecommendationRetriever(str(csv_path))

            patient = {
                key: records[0][key]
                for key in retriever.NUMERIC_FEATURES + retriever.CATEGORICAL_FEATURES
            }
            result = retriever.find_nearest(patient, top_k=3)
            changed_patient = patient.copy()
            changed_patient["glucose"] += 10
            changed_patient_result = retriever.find_nearest(changed_patient)
            patient_with_unseen_category = patient.copy()
            patient_with_unseen_category["gender"] = "Other"
            unseen_category_result = retriever.find_nearest(
                patient_with_unseen_category,
                top_k=1,
            )

        self.assertIsInstance(retriever.knn, KNeighborsClassifier)
        self.assertEqual(len(retriever.knn.classes_), len(labels))
        self.assertEqual(result["recommendations_raw"], labels[0])
        self.assertEqual(result["source_row_idx"], 100)
        self.assertAlmostEqual(result["distance"], 0.0)
        self.assertAlmostEqual(
            result["distance"],
            sum(result["group_distances"].values())
            / len(result["group_distances"]),
        )
        self.assertAlmostEqual(
            changed_patient_result["distance"],
            sum(changed_patient_result["group_distances"].values())
            / len(changed_patient_result["group_distances"]),
        )
        self.assertEqual(len(result["top_matches"]), 3)
        distances = [match["distance"] for match in result["top_matches"]]
        self.assertEqual(distances, sorted(distances))
        self.assertTrue(unseen_category_result["recommendations"])


if __name__ == "__main__":
    unittest.main()

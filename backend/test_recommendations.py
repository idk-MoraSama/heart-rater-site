import unittest

from backend.main import (
    ProfileInput,
    RECOMMENDATION_RETRIEVER,
    build_results,
)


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

    def test_build_results_include_nearest_record_recommendations(self):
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


if __name__ == "__main__":
    unittest.main()

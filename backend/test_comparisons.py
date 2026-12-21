import unittest

import pandas as pd

from backend.main import ProfileInput, build_comparisons


class BuildComparisonsTests(unittest.TestCase):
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
        self.cohort = pd.DataFrame({
            "age": [29, 30, 35, 40, 41, 80, 80],
            "bmi": [18, 20, 30, 40, 42, 25, 26],
            "glucose": [80, 90, 100, 110, 120, 130, 140],
            "cholesterol": [150, 160, 170, 180, 190, 200, 210],
            "systolic": [100, 110, 120, 130, 140, 150, 160],
            "diastolic": [60, 70, 80, 90, 100, 110, 120],
        })

    def test_builds_age_group_histograms_and_comparison_values(self):
        result = build_comparisons(self.profile, 30, self.cohort)

        self.assertEqual(result["ageLabel"], "Ages 30–40")
        self.assertEqual(len(result["metrics"]), 5)
        self.assertNotIn("model_score", [metric["key"] for metric in result["metrics"]])
        bmi = next(metric for metric in result["metrics"] if metric["key"] == "bmi")
        self.assertEqual(bmi["sampleSize"], 3)
        self.assertEqual(bmi["average"], 30)
        self.assertEqual(bmi["difference"], 0)
        self.assertEqual(bmi["cohortMinimum"], 20)
        self.assertEqual(bmi["cohortMaximum"], 40)
        self.assertEqual(sum(bucket["count"] for bucket in bmi["bins"]), 3)
        self.assertTrue(bmi["chartImage"].startswith("data:image/png;base64,"))

    def test_uses_top_coded_group_without_model_score_comparisons(self):
        profile = self.profile.model_copy(update={"age": 88})

        result = build_comparisons(profile, 30, self.cohort)

        self.assertEqual(result["ageLabel"], "80+ (age top-coded)")
        self.assertEqual(len(result["metrics"]), 5)
        self.assertTrue(all(metric["sampleSize"] == 2 for metric in result["metrics"]))
        self.assertNotIn("model_score", [metric["key"] for metric in result["metrics"]])

    def test_age_85_uses_the_top_coded_group(self):
        profile = self.profile.model_copy(update={"age": 85})

        result = build_comparisons(profile, 30, self.cohort)

        self.assertEqual(result["ageLabel"], "80+ (age top-coded)")
        self.assertEqual(result["metrics"][0]["sampleSize"], 2)

    def test_age_80_has_no_model_score_comparison(self):
        profile = self.profile.model_copy(update={"age": 80})

        result = build_comparisons(profile, 30, self.cohort)

        self.assertIn("80+", result["ageLabel"])
        self.assertNotIn("model_score", [metric["key"] for metric in result["metrics"]])


if __name__ == "__main__":
    unittest.main()

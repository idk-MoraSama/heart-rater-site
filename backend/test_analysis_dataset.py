import json
import tempfile
import unittest
from pathlib import Path

from backend.main import PersonalizedAnalysisResponse
from data.generate_analysis_dataset import (
    GenerationError,
    PROMPT_VERSION,
    _load_completed,
    build_model_input,
    build_user_prompt,
    filter_unsupported_conditions,
    validate_analysis,
)


class AnalysisDatasetTests(unittest.TestCase):
    def setUp(self):
        self.row = {
            "age": 35,
            "gender": "Female",
            "glucose": 90,
            "cholesterol": 180,
            "height": 170.2,
            "weight": 70.5,
            "systolic": 120.5,
            "diastolic": 80.5,
            "exercise_days": 3,
            "smoker": "Non-smoker",
            "bmi": 24.3,
            "pulse_pressure": 40,
            "model_score": 8.2,
            "died": 1,
            "vital_status": "Died",
            "follow_up_months": 60,
        }

    def test_only_dashboard_inputs_are_included_not_mortality_outcomes(self):
        model_input = build_model_input(self.row)
        prompt = build_user_prompt(model_input)

        self.assertIn("familyHistory", model_input["profile"])
        self.assertEqual(model_input["profile"]["familyHistory"], "Not available in the dataset")
        self.assertNotIn("died", prompt)
        self.assertNotIn("vital_status", prompt)
        self.assertNotIn("follow_up_months", prompt)
        self.assertIn("unvalidated model output", prompt)

    def test_validates_canonical_category_labels(self):
        output = {
            "recommendations": [{
                "category": "physical_activity",
                "title": "Add movement",
                "description": "Consider adding a regular walk when appropriate.",
            }],
            "possible_conditions": {"conditions": [{
                "category": "hypertension",
                "name": "Blood pressure topic",
                "reason": "The supplied measurement is elevated.",
                "next_step": "Discuss repeat measurements with a clinician.",
            }]},
        }

        self.assertEqual(validate_analysis(output), output)

    def test_api_response_uses_the_same_training_taxonomy(self):
        response = PersonalizedAnalysisResponse.model_validate({
            "recommendations": [{
                "category": "blood_pressure",
                "title": "Review blood pressure",
                "description": "Discuss repeat measurements with a clinician.",
            }],
            "possible_conditions": {"conditions": []},
        })

        self.assertEqual(response.recommendations[0].category, "blood_pressure")

    def test_rejects_unknown_training_categories(self):
        output = {
            "recommendations": [{
                "category": "uncontrolled_category",
                "title": "Add movement",
                "description": "Consider adding a regular walk when appropriate.",
            }],
            "possible_conditions": {"conditions": []},
        }

        with self.assertRaises(GenerationError):
            validate_analysis(output)

    def test_removes_condition_topics_not_supported_by_measurements(self):
        below_thresholds = {
            **self.row,
            "bmi": 29.9,
            "glucose": 99,
            "cholesterol": 199,
            "systolic": 120,
            "diastolic": 79,
        }
        model_input = build_model_input(below_thresholds)

        for category in ("hypertension", "dysglycemia", "dyslipidemia", "obesity"):
            output = {
                "recommendations": [{
                    "category": "general",
                    "title": "Routine follow-up",
                    "description": "Discuss routine checks with a healthcare professional.",
                }],
                "possible_conditions": {"conditions": [{
                    "category": category,
                    "name": "Measurement discussion",
                    "reason": "The measurement is below the discussion threshold.",
                    "next_step": "Discuss the measurement with a professional.",
                }]},
            }

            filtered = filter_unsupported_conditions(validate_analysis(output), model_input)

            self.assertEqual(filtered["possible_conditions"]["conditions"], [])

    def test_keeps_condition_topics_at_screening_thresholds(self):
        thresholds = {
            "hypertension": {"systolic": 130, "diastolic": 79},
            "dysglycemia": {"glucose": 100},
            "dyslipidemia": {"cholesterol": 200},
            "obesity": {"bmi": 30},
        }
        for category, measurements in thresholds.items():
            row = {**self.row, **measurements}
            output = {
                "recommendations": [{
                    "category": "general",
                    "title": "Routine follow-up",
                    "description": "Discuss routine checks with a healthcare professional.",
                }],
                "possible_conditions": {"conditions": [{
                    "category": category,
                    "name": "Measurement discussion",
                    "reason": "The supplied measurement meets the discussion threshold.",
                    "next_step": "Discuss confirmation with a healthcare professional.",
                }]},
            }

            filtered = filter_unsupported_conditions(
                validate_analysis(output),
                build_model_input(row),
            )

            self.assertEqual(
                [condition["category"] for condition in filtered["possible_conditions"]["conditions"]],
                [category],
            )

    def test_resume_uses_latest_retry_for_a_failed_record(self):
        source_hash = "source-hash"
        model = "qwen3:4b"
        model_digest = "model-digest"
        failed = {
            "record_id": "nhanes-00001",
            "prompt_version": PROMPT_VERSION,
            "model": model,
            "model_digest": model_digest,
            "source_sha256": source_hash,
            "status": "failed",
        }
        succeeded = {**failed, "status": "ok"}

        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "labels.jsonl"
            output_path.write_text(
                f"{json.dumps(failed)}\n{json.dumps(succeeded)}\n",
                encoding="utf-8",
            )

            completed = _load_completed(output_path, source_hash, model, model_digest)

        self.assertEqual(completed["nhanes-00001"]["status"], "ok")


if __name__ == "__main__":
    unittest.main()

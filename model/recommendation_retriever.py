"""K-nearest-neighbor recommendation classification for recommendation lib.csv."""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder


class RecommendationRetriever:
    N_NEIGHBORS = 5
    UNKNOWN_CATEGORY = "__unknown_category__"

    NUMERIC_FEATURES = [
        "age",
        "glucose",
        "cholesterol",
        "height",
        "weight",
        "systolic",
        "diastolic",
        "exercise_days",
        "bmi",
        "pulse_pressure",
    ]

    CATEGORICAL_FEATURES = ["gender", "smoker"]

    # Each group contributes equally. This prevents BMI from counting
    # as an additional independent body measurement, and likewise
    # prevents pulse pressure from overweighting blood pressure.
    FEATURE_GROUPS = {
        "age": ["age"],
        "gender": ["gender"],
        "glucose": ["glucose"],
        "cholesterol": ["cholesterol"],
        "body_measurements": ["height", "weight", "bmi"],
        "blood_pressure": ["systolic", "diastolic", "pulse_pressure"],
        "exercise": ["exercise_days"],
        "smoking": ["smoker"],
    }

    def __init__(self, csv_path: str):
        self.df = pd.read_csv(csv_path)

        self.required_columns = (
            self.NUMERIC_FEATURES
            + self.CATEGORICAL_FEATURES
            + ["conditions_json"]
        )

        missing_columns = [
            c for c in self.required_columns if c not in self.df.columns
        ]
        if missing_columns:
            raise ValueError(f"CSV is missing columns: {missing_columns}")

        self.df = self.df.dropna(
            subset=self.NUMERIC_FEATURES
            + self.CATEGORICAL_FEATURES
            + ["conditions_json"]
        ).copy()

        if self.df.empty:
            raise ValueError("No complete records are available.")

        # Verify that each recommendation can be parsed, without rewriting it.
        for row_number, raw_json in self.df["conditions_json"].items():
            try:
                json.loads(raw_json)
            except (TypeError, json.JSONDecodeError) as exc:
                raise ValueError(
                    f"Invalid conditions_json at CSV row {row_number}: {exc}"
                ) from exc

        self.ranges = {}
        for feature in self.NUMERIC_FEATURES:
            feature_range = (
                self.df[feature].max() - self.df[feature].min()
            )
            self.ranges[feature] = float(feature_range)

        self.feature_values = self.df[
            self.NUMERIC_FEATURES + self.CATEGORICAL_FEATURES
        ].copy()
        for feature in self.CATEGORICAL_FEATURES:
            self.feature_values[feature] = self.feature_values[feature].map(
                self._normalize_category
            )

        self.df = self.df.reset_index(drop=True)
        self.feature_values = self.feature_values.reset_index(drop=True)

        self.category_values = {
            feature: set(self.feature_values[feature])
            for feature in self.CATEGORICAL_FEATURES
        }
        categories = [
            sorted(self.category_values[feature] | {self.UNKNOWN_CATEGORY})
            for feature in self.CATEGORICAL_FEATURES
        ]

        self.numeric_scaler = MinMaxScaler(clip=True)
        self.numeric_scaler.fit(self.feature_values[self.NUMERIC_FEATURES])
        self.category_encoder = OneHotEncoder(
            categories=categories,
            handle_unknown="error",
            sparse_output=False,
        )
        self.category_encoder.fit(
            self.feature_values[self.CATEGORICAL_FEATURES]
        )

        training_features = self._transform_features(self.feature_values)
        self.knn = KNeighborsClassifier(
            n_neighbors=min(self.N_NEIGHBORS, len(self.df)),
            weights="distance",
            algorithm="brute",
            metric="manhattan",
        )
        self.knn.fit(
            training_features,
            self.df["conditions_json"].astype(str).to_numpy(),
        )

    @staticmethod
    def _normalize_category(value: Any) -> str:
        return str(value).strip().casefold()

    def _transform_features(self, features: pd.DataFrame) -> np.ndarray:
        numeric = self.numeric_scaler.transform(features[self.NUMERIC_FEATURES])
        group_count = len(self.FEATURE_GROUPS)
        # Equalize groups; a differing one-hot category has an L1 distance of 2.
        numeric_weights = np.array([
            1.0 / (
                group_count
                * len(next(
                    group_features
                    for group_features in self.FEATURE_GROUPS.values()
                    if feature in group_features
                ))
            )
            for feature in self.NUMERIC_FEATURES
        ])
        numeric *= numeric_weights

        categories = features[self.CATEGORICAL_FEATURES].copy()
        for feature in self.CATEGORICAL_FEATURES:
            categories[feature] = categories[feature].map(
                self._normalize_category
            ).map(
                lambda value: (
                    value
                    if value in self.category_values[feature]
                    else self.UNKNOWN_CATEGORY
                )
            )

        categorical = self.category_encoder.transform(categories)
        categorical_weights = np.concatenate([
            np.full(
                len(feature_categories),
                1.0 / (2 * group_count),
            )
            for feature_categories in self.category_encoder.categories_
        ])
        categorical *= categorical_weights

        return np.hstack((numeric, categorical))

    def _validate_patient(self, patient: dict[str, Any]) -> dict[str, Any]:
        required = self.NUMERIC_FEATURES + self.CATEGORICAL_FEATURES
        missing = [feature for feature in required if feature not in patient]
        if missing:
            raise ValueError(f"Missing input features: {missing}")

        cleaned = dict(patient)

        for feature in self.NUMERIC_FEATURES:
            try:
                cleaned[feature] = float(patient[feature])
            except (TypeError, ValueError):
                raise ValueError(
                    f"{feature} must be a numeric value; got {patient[feature]!r}"
                )
            if not np.isfinite(cleaned[feature]):
                raise ValueError(f"{feature} must be finite.")

        for feature in self.CATEGORICAL_FEATURES:
            if patient[feature] is None or not str(patient[feature]).strip():
                raise ValueError(f"{feature} cannot be empty.")

        return cleaned

    def _group_distance(
        self, group_features: list[str], patient: dict[str, Any], row: pd.Series
    ) -> float:
        component_distances = []

        for feature in group_features:
            if feature in self.NUMERIC_FEATURES:
                value_range = self.ranges[feature]
                if value_range == 0:
                    distance = 0.0
                else:
                    distance = abs(
                        patient[feature] - float(row[feature])
                    ) / value_range
                    distance = min(distance, 1.0)
            else:
                distance = float(
                    self._normalize_category(patient[feature])
                    != self._normalize_category(row[feature])
                )

            component_distances.append(distance)

        return float(np.mean(component_distances))

    def find_nearest(self, patient: dict[str, Any], top_k: int = 5) -> dict:
        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        patient = self._validate_patient(patient)
        query_features = pd.DataFrame([patient])
        transformed_query = self._transform_features(query_features)
        distances, indices = self.knn.kneighbors(
            transformed_query,
            n_neighbors=min(top_k, len(self.df)),
        )

        best_distance = float(distances[0][0])
        best_index = int(indices[0][0])
        best_row = self.df.iloc[best_index]
        best_group_distances = {
            group: self._group_distance(features, patient, best_row)
            for group, features in self.FEATURE_GROUPS.items()
        }
        predicted_json = str(self.knn.predict(transformed_query)[0])

        try:
            original_source_row_idx = int(best_row["source_row_idx"])
        except (KeyError, TypeError, ValueError):
            original_source_row_idx = None

        top_matches = []
        for distance, index in zip(distances[0], indices[0]):
            distance = float(distance)
            index = int(index)
            row = self.df.iloc[index]
            group_distances = {
                group: self._group_distance(features, patient, row)
                for group, features in self.FEATURE_GROUPS.items()
            }
            top_matches.append({
                "source_row_idx": (
                    int(row["source_row_idx"])
                    if "source_row_idx" in self.df.columns
                    else int(index)
                ),
                "distance": distance,
                "similarity_percent": (1.0 - distance) * 100.0,
                "group_distances": group_distances,
            })

        return {
            "source_row_idx": original_source_row_idx,
            "distance": best_distance,
            "similarity_percent": (1.0 - best_distance) * 100.0,
            "group_distances": best_group_distances,
            "recommendations_raw": predicted_json,
            "recommendations": json.loads(predicted_json),
            "top_matches": top_matches,
        }


if __name__ == "__main__":
    model = RecommendationRetriever("data/recommendation lib.csv")

    example_patient = {
        "age": 27.0,
        "gender": "Female",
        "glucose": 80.0,
        "cholesterol": 121.0,
        "height": 163.0,
        "weight": 60.4,
        "systolic": 90.0,
        "diastolic": 77.0,
        "exercise_days": 4.0,
        "smoker": "Non-smoker",
        "bmi": 22.7,
        "pulse_pressure": 40.0,
    }

    result = model.find_nearest(example_patient, top_k=5)

    print("Closest source row:", result["source_row_idx"])
    print(f"Distance: {result['distance']:.6f}")
    print(f"Similarity score: {result['similarity_percent']:.2f}%")
    print("\nOriginal recommendations:")
    print(result["recommendations_raw"])
    print("\nOther closest records:")
    for match in result["top_matches"]:
        print(match)

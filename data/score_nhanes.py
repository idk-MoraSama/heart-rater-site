"""Precompute model scores for the prepared NHANES reference cohort."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from model.predictor import predict_risks

ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILE = ROOT / "data" / "processed" / "nhanes_web_inputs_mortality_2007_2018.csv"
OUTPUT_FILE = ROOT / "data" / "nhanes_reference_scores.csv"


def run() -> None:
    if not SOURCE_FILE.exists():
        raise FileNotFoundError(
            f"Prepared NHANES data not found at {SOURCE_FILE}. "
            "Run data/prepare_nhanes.py first."
        )

    cohort = pd.read_csv(SOURCE_FILE)
    if cohort.empty:
        raise ValueError(f"Prepared NHANES data is empty: {SOURCE_FILE}")

    cohort["model_score"] = (pd.Series(predict_risks(cohort)) * 100).round(1)
    cohort.to_csv(OUTPUT_FILE, index=False)
    print(json.dumps({
        "source": str(SOURCE_FILE.relative_to(ROOT)),
        "output": str(OUTPUT_FILE.relative_to(ROOT)),
        "rows_scored": len(cohort),
        "model_score_min": float(cohort["model_score"].min()),
        "model_score_max": float(cohort["model_score"].max()),
    }, indent=2))


if __name__ == "__main__":
    run()

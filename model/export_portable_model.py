import gzip
import json
from pathlib import Path

import joblib

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "model" / "death_risk_model.pkl"
DESTINATION = ROOT / "model" / "death_risk_model.json.gz"


def export() -> None:
    classifier = joblib.load(SOURCE)
    booster = classifier.booster_
    model = booster.dump_model()
    if not model["objective"].startswith("binary"):
        raise ValueError("The portable predictor supports binary LightGBM models only.")

    model["portable_inference"] = {
        "categorical_features": ["gender", "smoker"],
        "categorical_values": booster.pandas_categorical,
        "sigmoid": float(booster.params.get("sigmoid", 1.0)),
    }

    with gzip.open(DESTINATION, "wt", encoding="utf-8", compresslevel=9) as output:
        json.dump(model, output, separators=(",", ":"))

    print(f"Exported portable model to {DESTINATION.relative_to(ROOT)}")


if __name__ == "__main__":
    export()

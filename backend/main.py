from datetime import datetime
from pathlib import Path
from typing import Any, Literal

import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from model.predictor import predict_risk
from model.recommendation_retriever import RecommendationRetriever
from backend.charting import comparison_chart

REFERENCE_COHORT_FILE = Path(__file__).resolve().parents[1] / "data" / "nhanes_reference_scores.csv"
RECOMMENDATION_DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "recommendation lib.csv"
if not REFERENCE_COHORT_FILE.is_file():
    raise FileNotFoundError(
        f"Precomputed NHANES reference data not found at {REFERENCE_COHORT_FILE}. "
        "Run `python -m data.score_nhanes` from the project root."
    )
REFERENCE_COHORT = pd.read_csv(REFERENCE_COHORT_FILE)
REQUIRED_REFERENCE_COLUMNS = {
    "age", "bmi", "glucose", "cholesterol", "systolic", "diastolic",
}
missing_reference_columns = REQUIRED_REFERENCE_COLUMNS.difference(REFERENCE_COHORT.columns)
if missing_reference_columns:
    raise ValueError(
        f"Precomputed NHANES reference data is missing columns: {sorted(missing_reference_columns)}"
    )
if not RECOMMENDATION_DATA_FILE.is_file():
    raise FileNotFoundError(f"Recommendation library not found at {RECOMMENDATION_DATA_FILE}.")
RECOMMENDATION_RETRIEVER = RecommendationRetriever(str(RECOMMENDATION_DATA_FILE))

class ProfileInput(BaseModel):
    age: int = Field(ge=18, le=90)
    gender: Literal["Female", "Male", "Other"]
    glucose: int = Field(ge=60, le=300)
    cholesterol: int = Field(ge=100, le=350)
    height: int = Field(ge=120, le=220)
    weight: int = Field(ge=30, le=200)
    systolic: int = Field(ge=80, le=200)
    diastolic: int = Field(ge=50, le=130)
    exerciseDays: int = Field(ge=0, le=7)
    smoker: Literal["Non-smoker", "Smoker"]

class AnalysisRequest(BaseModel):
    profile: ProfileInput

def calculate_risk(profile: ProfileInput) -> float:
    height_m = profile.height / 100
    bmi = profile.weight / (height_m * height_m)
    probability = predict_risk({
        "age": profile.age,
        "gender": profile.gender,
        "glucose": profile.glucose,
        "cholesterol": profile.cholesterol,
        "height": profile.height,
        "weight": profile.weight,
        "systolic": profile.systolic,
        "diastolic": profile.diastolic,
        "exercise_days": profile.exerciseDays,
        "smoker": profile.smoker,
        "bmi": bmi,
        "pulse_pressure": profile.systolic - profile.diastolic,
    })
    return round(float(probability) * 100, 1)

def risk_details(score: float) -> tuple[str, str]:
    if score < 30:
        return "Low risk", "low"
    if score < 60:
        return "Moderate risk", "moderate"
    return "High risk", "high"

def measurement_tone(is_healthy: bool) -> tuple[str, str]:
    return ("green", "Healthy baseline") if is_healthy else ("amber", "Worth monitoring")

def estimate_heart_rate(profile: ProfileInput, bmi: float) -> int:
    """Illustrative resting heart rate. A demo rule of thumb, not a measurement or clinical formula."""
    rate = 72.0
    rate -= 2 * (profile.exerciseDays - 3)
    rate += 7 if profile.smoker == "Smoker" else 0
    rate += 0.5 * max(0, bmi - 25)
    rate += 0.1 * max(0, profile.systolic - 120)
    return round(min(100, max(55, rate)))

def build_comparisons(
    profile: ProfileInput,
    bmi: float,
    cohort: pd.DataFrame,
) -> dict[str, Any]:
    age_lower = max(18, profile.age - 5)
    age_upper = min(80, profile.age + 5)
    if age_lower >= 80:
        peers = cohort[cohort["age"].eq(80)]
        age_label = "80+ (age top-coded)"
        age_note = "NHANES groups everyone aged 80 and older together, so the exact ±5-year group is unavailable."
    else:
        peers = cohort[cohort["age"].between(age_lower, age_upper)]
        age_label = (
            f"Ages {age_lower}–80+*"
            if age_upper == 80
            else f"Ages {age_lower}–{age_upper}"
        )
        age_note = (
            "The age-80 records include everyone aged 80 and older, so this group includes a broader age range."
            if age_upper == 80
            else ""
        )

    if peers.empty:
        raise ValueError(f"No NHANES reference records are available for {age_label}.")

    metrics = [
        ("bmi", "BMI", "BMI", bmi),
        ("glucose", "Fasting glucose", "mg/dL", float(profile.glucose)),
        ("cholesterol", "Total cholesterol", "mg/dL", float(profile.cholesterol)),
        ("systolic", "Systolic pressure", "mmHg", float(profile.systolic)),
        ("diastolic", "Diastolic pressure", "mmHg", float(profile.diastolic)),
    ]

    comparisons = []
    for column, label, unit, user_value in metrics:
        values = pd.to_numeric(peers[column], errors="coerce").dropna()
        if values.empty:
            raise ValueError(f"No reference values are available for {label} in {age_label}.")

        minimum = float(values.min())
        maximum = float(values.max())
        bin_count = 10
        if maximum > minimum:
            bin_width = (maximum - minimum) / bin_count
            counts = [0] * bin_count
            for value in values:
                index = min(int((float(value) - minimum) / bin_width), bin_count - 1)
                counts[index] += 1
            bins = [
                {
                    "value": minimum + (index + 0.5) * bin_width,
                    "count": count,
                }
                for index, count in enumerate(counts)
            ]
        else:
            bins = [{"value": minimum, "count": len(values)}]

        average = float(values.mean())
        chart_minimum = min(minimum, user_value, average)
        chart_maximum = max(maximum, user_value, average)
        if chart_minimum == chart_maximum:
            chart_minimum -= 0.5
            chart_maximum += 0.5
        comparisons.append({
            "key": column,
            "label": label,
            "unit": unit,
            "userValue": round(user_value, 2),
            "average": round(average, 2),
            "difference": round(user_value - average, 2),
            "sampleSize": int(len(values)),
            "ageLabel": age_label,
            "cohortMinimum": minimum,
            "cohortMaximum": maximum,
            "minimum": chart_minimum,
            "maximum": chart_maximum,
            "bins": bins,
        })

    for comparison in comparisons:
        comparison["chartImage"] = comparison_chart(comparison)

    return {"ageLabel": age_label, "ageNote": age_note, "metrics": comparisons}

def build_results(profile: ProfileInput) -> dict[str, Any]:
    height_m = profile.height / 100
    bmi = profile.weight / (height_m * height_m)
    current_risk = calculate_risk(profile)
    recommendations = RECOMMENDATION_RETRIEVER.find_nearest({
        "age": profile.age,
        "gender": profile.gender,
        "glucose": profile.glucose,
        "cholesterol": profile.cholesterol,
        "height": profile.height,
        "weight": profile.weight,
        "systolic": profile.systolic,
        "diastolic": profile.diastolic,
        "exercise_days": profile.exerciseDays,
        "smoker": profile.smoker,
        "bmi": bmi,
        "pulse_pressure": profile.systolic - profile.diastolic,
    })["recommendations"]
    label, tone = risk_details(current_risk)
    glucose_tone, glucose_note = measurement_tone(profile.glucose < 100)
    pressure_tone, pressure_note = measurement_tone(profile.systolic < 130)
    return {
        "measurements": {
            "bmi": {"value": f"{bmi:.1f}", "unit": "BMI", "note": "Within healthy range" if bmi < 25 else "Above healthy range", "tone": "green" if bmi < 25 else "amber", "icon": "◒"},
            "bloodPressure": {"value": f"{profile.systolic}/{profile.diastolic}", "unit": "mmHg", "note": pressure_note, "tone": pressure_tone, "icon": "⌁"},
            "glucose": {"value": str(profile.glucose), "unit": "mg/dL", "note": glucose_note, "tone": glucose_tone, "icon": "◈"},
        },
        "risk": {"score": current_risk, "label": label, "tone": tone, "meterWidth": f"{current_risk}%", "confidence": "Not validated", "explanation": f"Your digital twin currently shows a {label.lower()} profile based on the signals you have shared."},
        "twin": {"heartRate": estimate_heart_rate(profile, bmi), "balance": round(max(0, 100 - current_risk), 1), "signalQuality": "Demo", "updatedAt": datetime.now().strftime("%H:%M:%S")},
        "comparisons": build_comparisons(profile, bmi, REFERENCE_COHORT),
        "recommendations": recommendations,
    }

app = FastAPI(title="HealthTwin API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
def health_check():
    return {"status": "ok"}

@app.post("/api/analyze")
def analyze(request: AnalysisRequest):
    return build_results(request.profile)

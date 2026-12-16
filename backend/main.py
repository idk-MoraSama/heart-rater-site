import os
import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

import httpx
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from model.predictor import predict_risk

logger = logging.getLogger("uvicorn.error")

load_dotenv()

REFERENCE_COHORT_FILE = Path(__file__).resolve().parents[1] / "data" / "nhanes_reference_scores.csv"
if not REFERENCE_COHORT_FILE.is_file():
    raise FileNotFoundError(
        f"Precomputed NHANES reference data not found at {REFERENCE_COHORT_FILE}. "
        "Run `python -m data.score_nhanes` from the project root."
    )
REFERENCE_COHORT = pd.read_csv(REFERENCE_COHORT_FILE)
REQUIRED_REFERENCE_COLUMNS = {
    "age", "bmi", "glucose", "cholesterol", "systolic", "diastolic", "model_score",
}
missing_reference_columns = REQUIRED_REFERENCE_COLUMNS.difference(REFERENCE_COHORT.columns)
if missing_reference_columns:
    raise ValueError(
        f"Precomputed NHANES reference data is missing columns: {sorted(missing_reference_columns)}"
    )

class ProfileInput(BaseModel):
    age: int = Field(ge=18, le=90)
    gender: Literal["Female", "Male", "Other"]
    familyHistory: Literal["No", "Yes"]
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

class ChatMessage(BaseModel):
    sender: Literal["user", "assistant"]
    text: str

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list)
    profile: ProfileInput
    results: dict[str, Any]

RecommendationCategory = Literal[
    "physical_activity",
    "smoking",
    "weight",
    "blood_pressure",
    "blood_glucose",
    "cholesterol",
    "routine_care",
    "general",
]

ConditionCategory = Literal[
    "hypertension",
    "dysglycemia",
    "dyslipidemia",
    "obesity",
]

class PossibleCondition(BaseModel):
    category: ConditionCategory
    name: str = Field(min_length=1, max_length=120)
    reason: str = Field(min_length=1, max_length=500)
    next_step: str = Field(min_length=1, max_length=300)

class PossibleConditionsResponse(BaseModel):
    conditions: list[PossibleCondition] = Field(default_factory=list, max_length=3)

class Recommendation(BaseModel):
    category: RecommendationCategory
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=500)

class PersonalizedAnalysisResponse(BaseModel):
    recommendations: list[Recommendation] = Field(min_length=1, max_length=3)
    possible_conditions: PossibleConditionsResponse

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

def build_comparisons(
    profile: ProfileInput,
    bmi: float,
    current_risk: float,
    cohort: pd.DataFrame,
) -> dict[str, Any]:
    age_lower = max(18, profile.age - 5)
    age_upper = min(80, profile.age + 5)
    if age_lower >= 80:
        peers = cohort[cohort["age"].eq(80)]
        age_label = "80+ (age top-coded)"
        age_note = "NHANES groups everyone aged 80 and older together, so the exact ±5-year group and model-score comparison are unavailable."
    else:
        peers = cohort[cohort["age"].between(age_lower, age_upper)]
        age_label = (
            f"Ages {age_lower}–80+*"
            if age_upper == 80
            else f"Ages {age_lower}–{age_upper}"
        )
        age_note = (
            "The age-80 records include everyone aged 80 and older; the model-score comparison is omitted for this group."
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
    if profile.age <= 80 and age_upper < 80:
        metrics.append(("model_score", "Model score", "%", current_risk))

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

    return {"ageLabel": age_label, "ageNote": age_note, "metrics": comparisons}

def build_results(profile: ProfileInput) -> dict[str, Any]:
    height_m = profile.height / 100
    bmi = profile.weight / (height_m * height_m)
    current_risk = calculate_risk(profile)
    label, tone = risk_details(current_risk)
    glucose_tone, glucose_note = measurement_tone(profile.glucose < 100)
    pressure_tone, pressure_note = measurement_tone(profile.systolic < 130)
    return {
        "measurements": {
            "bmi": {"value": f"{bmi:.1f}", "unit": "BMI", "note": "Within healthy range" if bmi < 25 else "Above healthy range", "tone": "green" if bmi < 25 else "amber", "icon": "◒"},
            "bloodPressure": {"value": f"{profile.systolic}/{profile.diastolic}", "unit": "mmHg", "note": pressure_note, "tone": pressure_tone, "icon": "⌁"},
            "glucose": {"value": str(profile.glucose), "unit": "mg/dL", "note": glucose_note, "tone": glucose_tone, "icon": "◈"},
        },
        "risk": {"score": current_risk, "label": label, "tone": tone, "meterWidth": f"{current_risk}%", "confidence": "94%", "explanation": f"Your digital twin currently shows a {label.lower()} profile based on the signals you have shared."},
        "twin": {"heartRate": 72, "balance": round(max(0, 100 - current_risk), 1), "signalQuality": "Excellent", "updatedAt": datetime.now().strftime("%H:%M:%S")},
        "comparisons": build_comparisons(profile, bmi, current_risk, REFERENCE_COHORT),
        "recommendations": [],
        "possibleConditions": [],
    }

async def generate_personalized_analysis(profile: ProfileInput, results: dict[str, Any]) -> PersonalizedAnalysisResponse:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="Personalized analysis is unavailable because GEMINI_API_KEY is not configured.")

    prompt = f"""
Review this confirmed HealthTwin profile and calculated dashboard result. Generate personalized
educational recommendations based on the supplied profile and results, and possible conditions
that may be worth discussing with a qualified healthcare professional.

PROFILE:
{profile.model_dump_json(indent=2)}

RESULTS:
{json.dumps(results, indent=2)}

Return 1-3 practical, non-prescriptive recommendations relevant to the supplied data. Every
recommendation must have one category from: physical_activity, smoking, weight, blood_pressure,
blood_glucose, cholesterol, routine_care, general. Explain each briefly and do not suggest starting,
stopping, or changing medication. Avoid unsupported assumptions.

Return zero to three possible conditions to discuss with a qualified professional, only when the
available measurements support raising the topic. Use one category from: hypertension, dysglycemia,
dyslipidemia, obesity. These are discussion topics, not diagnoses or predictions. Do not infer
symptoms, history, or tests that are not supplied. Do not provide percentages or probabilities.

Return JSON only in exactly this shape:
{{"recommendations":[{{"category":"physical_activity","title":"string","description":"string"}}],"possible_conditions":{{"conditions":[{{"category":"hypertension","name":"string","reason":"string","next_step":"string"}}]}}}}
"""
    payload = {
        "system_instruction": {"parts": [{"text": "You are a cautious health education assistant. Return only valid JSON. Never diagnose or prescribe."}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 2500,
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "recommendations": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "category": {"type": "STRING", "enum": [
                                    "physical_activity", "smoking", "weight", "blood_pressure",
                                    "blood_glucose", "cholesterol", "routine_care", "general",
                                ]},
                                "title": {"type": "STRING"},
                                "description": {"type": "STRING"},
                            },
                            "required": ["category", "title", "description"],
                        },
                    },
                    "possible_conditions": {
                        "type": "OBJECT",
                        "properties": {
                            "conditions": {
                                "type": "ARRAY",
                                "items": {
                                    "type": "OBJECT",
                                    "properties": {
                                        "category": {"type": "STRING", "enum": [
                                            "hypertension", "dysglycemia", "dyslipidemia", "obesity",
                                        ]},
                                        "name": {"type": "STRING"},
                                        "reason": {"type": "STRING"},
                                        "next_step": {"type": "STRING"},
                                    },
                                    "required": ["category", "name", "reason", "next_step"],
                                },
                            },
                        },
                        "required": ["conditions"],
                    },
                },
                "required": ["recommendations", "possible_conditions"],
            },
        },
    }
    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(endpoint, params={"key": api_key}, json=payload)
            if response.is_error:
              logger.error(
                  "Gemini analysis returned HTTP %s: %s",
                  response.status_code,
                  response.text
              )

              raise HTTPException(
                  status_code=502,
                  detail=f"Gemini analysis failed with status {response.status_code}."
              )
            response.raise_for_status()
            data = response.json()

        candidate = data["candidates"][0]
        if candidate.get("finishReason") == "MAX_TOKENS":
            raise ValueError("Gemini response exceeded the configured output token limit.")
        text = "".join(part.get("text", "") for part in candidate["content"]["parts"]).strip()
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text).strip()
        json_start = text.find("{")
        if json_start < 0:
            raise ValueError("Gemini returned no JSON object.")
        raw, _ = json.JSONDecoder().raw_decode(text[json_start:])
        return PersonalizedAnalysisResponse.model_validate(raw)
    except HTTPException:
        raise
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as error:
        logger.exception("Gemini personalized analysis failed")
        raise HTTPException(
            status_code=502,
            detail="Gemini could not generate a valid personalized analysis. Please try again.",
        ) from error

app = FastAPI(title="HealthTwin API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SITE_CONTEXT = """
You are the HealthTwin guide inside an educational digital health prototype.

HealthTwin displays a digital-twin-style dashboard for exploring health signals. The left panel
collects age, gender, family history, fasting glucose, cholesterol, height, weight, systolic and
diastolic blood pressure, exercise frequency, and smoking status. Confirming data sends the profile
to the backend. The center displays measurements, a risk assessment, a digital twin visualization,
age-group reference distributions, and general health recommendations. The charts compare
measurements with NHANES participants within roughly five years of the supplied age. The model
score comparison is omitted where the reference ages are top-coded. These comparisons are
educational, not validated clinical assessments. The right panel is this assistant.

The center may also show AI-assisted possible conditions to discuss. These entries are educational
topics generated from the supplied profile and calculated results, not diagnoses or predictions.
Do not present unsupported percentages or probabilities.

Gemini generates educational recommendations and possible conditions from the supplied profile and
calculated results. Categories are fixed labels for consistency; the text is not validated clinical
guidance or ground truth.

Treat the supplied profile and results as the current confirmed dashboard state. Answer general
questions and questions that are only partially related to HealthTwin as well; do not force every
answer back to the app. Clearly distinguish general information from dashboard information when useful.
Never diagnose, prescribe, or tell a user to start, stop, or change medication. Encourage the user to
consult a qualified healthcare professional for personal medical decisions. Be concise, calm, and
transparent about uncertainty.
"""

@app.get("/api/health")
def health_check():
    return {"status": "ok"}

@app.post("/api/analyze")
async def analyze(request: AnalysisRequest):
    results = build_results(request.profile)
    generated = await generate_personalized_analysis(request.profile, results)
    results["recommendations"] = [
        [f"{index:02}", recommendation.title, recommendation.description, recommendation.category]
        for index, recommendation in enumerate(generated.recommendations, start=1)
    ]
    results["possibleConditions"] = [
        condition.model_dump()
        for condition in generated.possible_conditions.conditions
    ]
    return results

@app.post("/api/chat")
async def chat(request: ChatRequest):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="GEMINI_API_KEY is not configured on the backend.")

    history = "\n".join(f"{item.sender}: {item.text}" for item in request.history[-12:])
    prompt = f"""
Current confirmed user profile:
{request.profile.model_dump_json(indent=2)}

Current dashboard results:
{request.results}

Recent conversation:
{history or "No previous conversation."}

User question:
{request.message}
"""
    payload = {
        "system_instruction": {"parts": [{"text": SITE_CONTEXT}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 1200},
    }
    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(endpoint, params={"key": api_key}, json=payload)
            response.raise_for_status()
            data = response.json()
        parts = data["candidates"][0]["content"]["parts"]
        reply = "".join(part.get("text", "") for part in parts).strip()
        if not reply:
            raise ValueError("Gemini returned no text parts.")
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as error:
        logger.exception("Gemini chat request failed")
        raise HTTPException(status_code=502, detail="Gemini could not generate a reply. Please try again.") from error

    return {"reply": reply}

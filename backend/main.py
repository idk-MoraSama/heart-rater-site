import os
import json
import re
from datetime import datetime
from typing import Any, Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()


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


class TreatmentInput(BaseModel):
    medication: Literal["None", "Metformin", "Statin", "Antihypertensive"]
    therapy: Literal[
        "None",
        "Structured Exercise Therapy",
        "Dietary / Nutrition Therapy",
        "Smoking Cessation Program",
    ]


class AnalysisRequest(BaseModel):
    profile: ProfileInput
    treatment: TreatmentInput


class ChatMessage(BaseModel):
    sender: Literal["user", "assistant"]
    text: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list)
    profile: ProfileInput
    treatment: TreatmentInput
    results: dict[str, Any]


class PossibleCondition(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    percentage: float = Field(ge=0, le=100)
    reason: str = Field(min_length=1, max_length=500)
    next_step: str = Field(min_length=1, max_length=300)


class PossibleConditionsResponse(BaseModel):
    conditions: list[PossibleCondition] = Field(default_factory=list, max_length=3)


class PredictionRecommendation(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(min_length=1, max_length=400)


class PredictionResponse(BaseModel):
    treatment: dict[str, Any]
    trend: dict[str, list[float]]
    recommendations: list[PredictionRecommendation] = Field(default_factory=list, max_length=3)


def calculate_risk(profile: ProfileInput, treatment: TreatmentInput | None = None) -> float:
    treatment = treatment or TreatmentInput(medication="None", therapy="None")
    height_m = profile.height / 100
    bmi = profile.weight / (height_m * height_m)
    score = min(profile.age * 0.4, 30)

    if bmi >= 30:
        score += 20
    elif bmi >= 25:
        score += 10
    if profile.systolic >= 140:
        score += 15
    elif profile.systolic >= 130:
        score += 8
    if profile.glucose >= 126:
        score += 20
    elif profile.glucose >= 100:
        score += 10
    if profile.cholesterol >= 240:
        score += 10
    elif profile.cholesterol >= 200:
        score += 5
    if profile.smoker == "Smoker":
        score += 15
    if profile.familyHistory == "Yes":
        score += 10

    score -= profile.exerciseDays * 2
    if treatment.medication != "None":
        score -= 12
    if treatment.therapy != "None":
        score -= 8
    return round(max(0, min(100, score)), 1)


def risk_details(score: float) -> tuple[str, str]:
    if score < 30:
        return "Low risk", "low"
    if score < 60:
        return "Moderate risk", "moderate"
    return "High risk", "high"


def build_simulated_profile(profile: ProfileInput, treatment: TreatmentInput) -> ProfileInput:
    values = profile.model_dump()
    if treatment.therapy == "Structured Exercise Therapy":
        values["exerciseDays"] = min(7, profile.exerciseDays + 3)
    elif treatment.therapy == "Dietary / Nutrition Therapy":
        values["glucose"] = max(60, profile.glucose - 15)
        values["cholesterol"] = max(100, profile.cholesterol - 20)
    elif treatment.therapy == "Smoking Cessation Program":
        values["smoker"] = "Non-smoker"

    if treatment.medication == "Metformin":
        values["glucose"] = max(60, values["glucose"] - 25)
    elif treatment.medication == "Statin":
        values["cholesterol"] = max(100, values["cholesterol"] - 40)
    elif treatment.medication == "Antihypertensive":
        values["systolic"] = max(80, values["systolic"] - 15)
    return ProfileInput(**values)


def measurement_tone(is_healthy: bool) -> tuple[str, str]:
    return ("green", "Healthy baseline") if is_healthy else ("amber", "Worth monitoring")


def build_recommendations(profile: ProfileInput, bmi: float) -> list[list[str]]:
    recommendations = []
    if bmi >= 25:
        recommendations.append(["01", "Weight management", "A gradual 5-10% reduction can meaningfully lower your current risk profile."])
    if profile.exerciseDays < 4:
        recommendations.append(["02", "Move a little more", "Adding one active day this week is a simple place to start."])
    if profile.smoker == "Smoker":
        recommendations.append(["03", "Smoking cessation", "Stopping is one of the most impactful changes for long-term health."])
    if profile.systolic >= 130:
        recommendations.append(["04", "Monitor blood pressure", "Your reading is elevated. Consider discussing a monitoring plan with a clinician."])
    if profile.glucose >= 100:
        recommendations.append(["05", "Watch glucose trends", "Consistent readings can reveal more than a single measurement."])
    return recommendations or [["01", "Keep your rhythm", "Your current profile looks balanced. Consistency is doing a lot of work here."]]


def build_results(profile: ProfileInput, treatment: TreatmentInput) -> dict[str, Any]:
    height_m = profile.height / 100
    bmi = profile.weight / (height_m * height_m)
    current_risk = calculate_risk(profile)
    simulated_profile = build_simulated_profile(profile, treatment)
    simulated_risk = calculate_risk(simulated_profile, treatment)
    label, tone = risk_details(current_risk)
    change = round(current_risk - simulated_risk, 1)
    glucose_tone, glucose_note = measurement_tone(profile.glucose < 100)
    pressure_tone, pressure_note = measurement_tone(profile.systolic < 130)
    if change > 0:
        message = f"This plan could lower your risk score by {change:.1f} points."
        change_label, change_tone, message_icon = f"- {change:.1f}", "positive", "↘"
    elif change < 0:
        message = f"This plan may increase projected risk by {abs(change):.1f} points."
        change_label, change_tone, message_icon = f"+ {abs(change):.1f}", "negative", "↗"
    else:
        message = "Choose an intervention to see its projected effect." if treatment.medication == "None" and treatment.therapy == "None" else "This plan produces no projected score change in the current model."
        change_label, change_tone, message_icon = "± 0.0", "", "→"

    no_intervention = [min(100, current_risk + year * 2) for year in range(6)]
    with_treatment = [round(current_risk + (simulated_risk - current_risk) * (year / 5), 1) for year in range(6)]
    return {
        "measurements": {
            "bmi": {"value": f"{bmi:.1f}", "unit": "BMI", "note": "Within healthy range" if bmi < 25 else "Above healthy range", "tone": "green" if bmi < 25 else "amber", "icon": "◒"},
            "bloodPressure": {"value": f"{profile.systolic}/{profile.diastolic}", "unit": "mmHg", "note": pressure_note, "tone": pressure_tone, "icon": "⌁"},
            "glucose": {"value": str(profile.glucose), "unit": "mg/dL", "note": glucose_note, "tone": glucose_tone, "icon": "◈"},
        },
        "risk": {"score": current_risk, "label": label, "tone": tone, "meterWidth": f"{current_risk}%", "confidence": "94%", "explanation": f"Your digital twin currently shows a {label.lower()} profile based on the signals you have shared."},
        "twin": {"heartRate": 72, "balance": round(max(0, 100 - current_risk), 1), "signalQuality": "Excellent", "updatedAt": datetime.now().strftime("%H:%M:%S")},
        "treatment": {"simulatedRisk": simulated_risk, "changeLabel": change_label, "changeTone": change_tone, "messageIcon": message_icon, "message": message},
        "trend": {"noIntervention": no_intervention, "withTreatment": with_treatment},
        "recommendations": build_recommendations(profile, bmi),
        "possibleConditions": [],
    }


async def ask_gemini_for_conditions(profile: ProfileInput, results: dict[str, Any]) -> list[dict[str, Any]]:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return []

    prompt = f"""
Review this confirmed HealthTwin profile and calculated dashboard result:

PROFILE:
{profile.model_dump_json(indent=2)}

RESULTS:
{json.dumps(results, indent=2)}

Return up to three health conditions that may be worth discussing with a qualified healthcare
professional based only on the supplied information. This is not a diagnosis. Do not invent
symptoms, history, tests, or certainty. A percentage must be a non-diagnostic model relevance
estimate, not a medical probability, and should never be described as proof that the person has a
condition. Use an empty conditions list when the information is insufficient.

Return JSON only in exactly this shape:
{{"conditions":[{{"name":"string","percentage":0,"reason":"string","next_step":"string"}}]}}
"""
    payload = {
        "system_instruction": {"parts": [{"text": "You are a cautious health education assistant. Return only valid JSON. Never diagnose or prescribe."}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1600, "responseMimeType": "application/json"},
    }
    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(endpoint, params={"key": api_key}, json=payload)
            response.raise_for_status()
            data = response.json()
        text = "".join(part.get("text", "") for part in data["candidates"][0]["content"]["parts"]).strip()
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text).strip()
        json_start = text.find("{")
        if json_start < 0:
            raise ValueError("Gemini returned no JSON object.")
        raw, _ = json.JSONDecoder().raw_decode(text[json_start:])
        raw_conditions = raw.get("conditions", []) if isinstance(raw, dict) else raw
        normalized = []
        for item in raw_conditions:
            percentage = item.get("percentage", item.get("probability", 0))
            if isinstance(percentage, str):
                percentage = percentage.replace("%", "").strip()
            normalized.append({
                "name": item.get("name", item.get("condition", "")),
                "percentage": percentage,
                "reason": item.get("reason", item.get("explanation", "")),
                "next_step": item.get("next_step", item.get("nextStep", "Discuss this with a qualified healthcare professional.")),
            })
        parsed = PossibleConditionsResponse.model_validate({"conditions": normalized})
        return [condition.model_dump() for condition in parsed.conditions]
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError):
        return []


async def ask_gemini_for_predictions(profile: ProfileInput, treatment: TreatmentInput, results: dict[str, Any]) -> dict[str, Any] | None:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None

    prompt = f"""
Use the confirmed profile, selected treatment, and deterministic baseline below to create an educational, non-clinical prediction bundle for the HealthTwin dashboard.

PROFILE:
{profile.model_dump_json(indent=2)}

SELECTED TREATMENT:
{treatment.model_dump_json(indent=2)}

DETERMINISTIC BASELINE:
{json.dumps(results, indent=2)}

Return JSON only in exactly this shape:
{{
  "treatment": {{"simulatedRisk": 0, "changeLabel": "string", "changeTone": "positive|negative|", "messageIcon": "string", "message": "string"}},
  "trend": {{"noIntervention": [0,0,0,0,0,0], "withTreatment": [0,0,0,0,0,0]}},
  "recommendations": [{{"title":"string","body":"string"}}]
}}

Return exactly six numeric trend points in each array, from now through five years. Keep every risk
value between 0 and 100. Make the treatment response, trend narrative, and recommendations cautious
educational simulations based on the supplied data. Do not diagnose, prescribe, or claim clinical
certainty. Return no more than three concise recommendations.
"""
    payload = {
        "system_instruction": {"parts": [{"text": "You are a cautious health education assistant. Return only valid JSON. Never diagnose or prescribe."}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.25, "maxOutputTokens": 1800, "responseMimeType": "application/json"},
    }
    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(endpoint, params={"key": api_key}, json=payload)
            response.raise_for_status()
            data = response.json()
        text = "".join(part.get("text", "") for part in data["candidates"][0]["content"]["parts"]).strip()
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text).strip()
        json_start = text.find("{")
        if json_start < 0:
            raise ValueError("Gemini returned no JSON object.")
        raw, _ = json.JSONDecoder().raw_decode(text[json_start:])
        parsed = PredictionResponse.model_validate(raw)
        if len(parsed.trend.get("noIntervention", [])) != 6 or len(parsed.trend.get("withTreatment", [])) != 6:
            raise ValueError("Gemini returned an invalid trend length.")
        if not all(0 <= point <= 100 for values in parsed.trend.values() for point in values):
            raise ValueError("Gemini returned an invalid trend value.")
        recommendations = [[f"{index:02d}", item.title, item.body] for index, item in enumerate(parsed.recommendations, 1)]
        return {"treatment": parsed.treatment, "trend": parsed.trend, "recommendations": recommendations}
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError):
        return None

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
diastolic blood pressure, exercise frequency, and smoking status. Confirm data sends the profile
and treatment selection to the backend. The center displays measurements, a risk assessment, a
digital twin visualization, treatment scenario output, a five-year trend, and recommendations.
The treatment simulator accepts a medication choice and therapy program. The right panel is this
assistant.

The center may also show AI-assisted possible conditions to discuss. These entries are non-diagnostic
relevance estimates generated from the supplied profile and calculated results. Never present them
as proof, diagnosis, or medical probability.

The backend uses transparent formulas for measurements and baseline risk. Gemini may provide
carefully labeled educational simulations for treatment response, five-year trend, recommendations,
and possible conditions. Do not present any of these as validated clinical predictions or diagnoses.
Treat the supplied profile and results as the current confirmed dashboard state.
Answer general questions and questions that are only partially related to HealthTwin as well; do
not force every answer back to the app. Clearly distinguish general information from dashboard
information when useful. Never diagnose, prescribe, or tell a user to start, stop, or change
medication. Encourage the user to consult a qualified healthcare professional for personal medical
decisions. Be concise, calm, and transparent about uncertainty.
"""


@app.get("/api/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/analyze")
async def analyze(request: AnalysisRequest):
    results = build_results(request.profile, request.treatment)
    results["possibleConditions"] = await ask_gemini_for_conditions(request.profile, results)
    predictions = await ask_gemini_for_predictions(request.profile, request.treatment, results)
    if predictions:
        results.update(predictions)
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

Current treatment selection:
{request.treatment.model_dump_json(indent=2)}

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
        raise HTTPException(status_code=502, detail="Gemini did not return a usable response.") from error

    return {"reply": reply}

import os
import json
import logging
import re
from datetime import datetime
from typing import Any, Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from model.predictor import predict_risk

logger = logging.getLogger("uvicorn.error")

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

class PossibleCondition(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    percentage: float = Field(ge=0, le=100)
    reason: str = Field(min_length=1, max_length=500)
    next_step: str = Field(min_length=1, max_length=300)

class PossibleConditionsResponse(BaseModel):
    conditions: list[PossibleCondition] = Field(default_factory=list, max_length=3)

class Recommendation(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=500)

class PersonalizedAnalysisResponse(BaseModel):
    recommendations: list[Recommendation] = Field(min_length=1, max_length=5)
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

Return 1-5 practical, non-prescriptive recommendations relevant to the actual profile. Explain each
briefly and do not suggest starting, stopping, or changing medication. Avoid unsupported assumptions.
Return up to three possible conditions to discuss with a professional, based only on the supplied
information. This is not a diagnosis. Do not invent symptoms, history, or tests. A percentage must be
a non-diagnostic relevance estimate, not a medical probability, and must not be presented as proof.

Return JSON only in exactly this shape:
{{"recommendations":[{{"title":"string","description":"string"}}],"possible_conditions":{{"conditions":[{{"name":"string","percentage":0,"reason":"string","next_step":"string"}}]}}}}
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
                                "title": {"type": "STRING"},
                                "description": {"type": "STRING"},
                            },
                            "required": ["title", "description"],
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
                                        "name": {"type": "STRING"},
                                        "percentage": {"type": "NUMBER"},
                                        "reason": {"type": "STRING"},
                                        "next_step": {"type": "STRING"},
                                    },
                                    "required": ["name", "percentage", "reason", "next_step"],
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
and general health recommendations. The right panel is this assistant.

The center may also show AI-assisted possible conditions to discuss. These entries are non-diagnostic
relevance estimates generated from the supplied profile and calculated results. Never present them
as proof, diagnosis, or medical probability.

Gemini generates educational recommendations and possible conditions from the supplied profile and
calculated results. These are not validated clinical predictions or diagnoses.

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
        [f"{index:02}", recommendation.title, recommendation.description]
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

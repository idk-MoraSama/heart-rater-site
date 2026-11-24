# HealthTwin

HealthTwin is an educational health-dashboard prototype. It lets a person enter a small set of health and lifestyle details, view a model-generated risk estimate and basic measurements, and get AI-written educational guidance. It is designed to make health signals easier to explore, not to diagnose or replace a healthcare professional.

## What the web app does

1. **Collects profile information.** The left panel accepts age, gender, family history, fasting glucose, cholesterol, height, weight, systolic and diastolic blood pressure, exercise frequency, and smoking status. Users enter or select the values themselves; there is no connected wearable or live medical-device feed.
2. **Calculates and displays measurements.** The backend calculates BMI and pulse pressure from the submitted values and returns BMI, blood pressure, and glucose cards with simple status labels.
3. **Estimates risk.** A saved scikit-learn model (`model/death_risk_model.pkl`) calculates a percentage score. The dashboard categorizes it as low, moderate, or high risk and displays a risk meter. Model inputs include age, gender, glucose, cholesterol, height, weight, blood pressure, exercise frequency, smoking status, and derived BMI and pulse pressure. Family history is collected and included in the profile sent for AI analysis, but it is not currently passed into this model.
4. **Shows the result visually.** The center dashboard displays the measurement cards, risk assessment, and a slowly rotating 3D human illustration loaded with Three.js. The illustration is a visual aid, not a patient-specific anatomical simulation. The displayed heart-rate value is currently a fixed demo value, not a reading from a sensor.
5. **Provides AI-generated guidance.** Gemini produces personalized educational recommendations and up to three possible conditions to discuss with a qualified professional. Any condition percentage is a non-diagnostic relevance estimate, not a medical probability or diagnosis.
6. **Answers questions in chat.** The right-hand HealthTwin guide uses Gemini to answer questions with the confirmed profile, dashboard results, and recent conversation as context. Its replies are informational, not medical advice.

### What it does not do

HealthTwin is a prototype, not a validated clinical tool. Its score and AI-generated content must not be used for diagnosis, treatment decisions, or medication changes. The app does not connect to wearables, offer real-time monitoring, or save profiles to a database. The displayed “94%” model-confidence label is currently hardcoded in the backend; it is not calculated from an individual's prediction and should not be interpreted as validated confidence.

The repository also contains treatment-simulation and five-year risk-trend components, but these are not currently connected to the main dashboard and should not be presented as working app features.

## How the pieces fit together

```text
React dashboard (Vite)
  ├─ User edits a profile and confirms it
  ├─ POST /api/analyze ──> FastAPI validates the profile
  │                        ├─ scikit-learn model calculates risk
  │                        └─ Gemini generates recommendations and possible conditions
  └─ POST /api/chat ──────> FastAPI sends the question and context to Gemini
```

- **Frontend:** React builds the dashboard and interactive forms; Vite serves the development app and creates production builds. CSS styles the interface. Three.js and a glTF asset render the rotating human illustration. React Markdown formats assistant replies.
- **Backend:** FastAPI provides the HTTP API, and Pydantic validates request data. `/api/health` checks that the API is reachable; `/api/analyze` returns measurements, risk, recommendations, and possible conditions; `/api/chat` returns an assistant reply.
- **Risk model:** The serialized model is loaded with Joblib and receives a Pandas data frame. Scikit-learn 1.6.1 is pinned because it matches the version used to create the saved model.
- **AI services:** The backend calls the Gemini API for analysis text and chat. HTTPX makes those requests, and `python-dotenv` loads local environment variables.
- **No database:** The current prototype does not persist user profiles or results. Submitting an analysis sends the profile to the backend, and Gemini receives the profile and calculated results for its response.

## Pitch speech

> HealthTwin is an educational digital-health dashboard that helps people make sense of a few important health signals. A user enters details such as age, blood pressure, glucose, cholesterol, activity, and smoking status. HealthTwin calculates basic measurements and uses a saved machine-learning model to show a risk estimate in a clear visual dashboard. It can also use AI to explain the results, suggest general next steps, and help users prepare questions to discuss with a healthcare professional. The idea is to make health information easier to understand and explore—not to replace medical care. HealthTwin is currently a prototype, and its predictions and AI-generated guidance are not clinically validated.

## Run locally

Open two PowerShell terminals in this folder.

The saved model in `model/death_risk_model.pkl` was created with scikit-learn 1.6.1.
Use Python 3.13 and the pinned backend requirements so the serialized model is loaded
with its matching scikit-learn version.

**Backend**

```powershell
py -3.13 -m venv .venv313
.\.venv313\Scripts\python.exe -m pip install -r .\backend\requirements.txt
.\.venv313\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

**Frontend**

```powershell
npm.cmd install
npm.cmd run dev
```

Open the URL printed by Vite (normally `http://localhost:5173`).

To check the backend directly, open `http://127.0.0.1:8000/docs` or `http://127.0.0.1:8000/api/health`.

Both profile analysis (including personalized recommendations and possible conditions) and chat need `GEMINI_API_KEY` in the root `.env` file. Without it, the API does not return a complete analysis or chat response.

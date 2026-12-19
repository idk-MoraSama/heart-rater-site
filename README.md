# HealthTwin

HealthTwin is an educational health-dashboard prototype. It lets a person enter a small set of health and lifestyle details and view a local model-generated risk estimate and basic measurements. It is designed to make health signals easier to explore, not to diagnose or replace a healthcare professional.

## What the web app does

1. **Collects profile information.** The left panel accepts age, gender, family history, fasting glucose, cholesterol, height, weight, systolic and diastolic blood pressure, exercise frequency, and smoking status. Users enter or select the values themselves; there is no connected wearable or live medical-device feed.
2. **Calculates and displays measurements.** The local backend calculates BMI and pulse pressure from the submitted values and returns BMI, blood pressure, and glucose cards with simple status labels.
3. **Estimates risk.** A portable export of the saved LightGBM model (`model/death_risk_model.json.gz`) calculates a percentage score without requiring LightGBM's native runtime library. The dashboard categorizes it as low, moderate, or high risk and displays a risk meter. Model inputs include age, gender, glucose, cholesterol, height, weight, blood pressure, exercise frequency, smoking status, and derived BMI and pulse pressure. Family history is collected but is not currently passed into this model.
4. **Shows the result visually.** The center dashboard displays the measurement cards, risk assessment, and a slowly rotating 3D human illustration loaded with Three.js. The illustration is a visual aid, not a patient-specific anatomical simulation. The displayed heart-rate value is currently a fixed demo value, not a reading from a sensor.
5. **Classifies recommendations locally.** On confirmation, a scikit-learn `KNeighborsClassifier` trained on `data/recommendation lib.csv` uses the profile's numeric and categorical features to select one of the recommendation labels present in that file. It uses five neighbors with distance-weighted voting; the closest source records are also returned as match details. This is an experimental classification over generated labels, not a validated medical prediction or diagnosis.

### What it does not do

HealthTwin is a prototype, not a validated clinical tool. Its score must not be used for diagnosis, treatment decisions, or medication changes. The app does not connect to wearables, offer real-time monitoring, or save profiles to a database. The displayed “94%” model-confidence label is currently hardcoded in the backend; it is not calculated from an individual's prediction and should not be interpreted as validated confidence.

The repository also contains treatment-simulation and five-year risk-trend components, but these are not currently connected to the main dashboard and should not be presented as working app features.

## How the pieces fit together

```text
React dashboard (Vite)
  ├─ User edits a profile and confirms it
  ├─ POST /api/analyze ──> FastAPI validates the profile
  │                        ├─ scikit-learn model calculates risk
  │                        ├─ local formulas calculate measurements and cohort comparisons
  │                        └─ scikit-learn KNN classifies recommendations from the local CSV library
```

- **Frontend:** React builds the dashboard and interactive forms; Vite serves the development app and creates production builds. CSS styles the interface. Three.js and a glTF asset render the rotating human illustration.
- **Backend:** FastAPI provides a local HTTP interface, and Pydantic validates submitted profiles. `/api/health` checks that the local service is reachable; `/api/analyze` returns measurements, risk, cohort comparisons, and recommendations classified from the local CSV library.
- **Risk model:** Risk inference uses a compressed LightGBM tree export evaluated in pure Python, avoiding a platform-specific OpenMP library requirement. The original Joblib model and the export script are retained for verifying and regenerating the portable model.
- **Recommendation classifier:** At backend startup, scikit-learn fits a distance-weighted `KNeighborsClassifier` (`k=5`) to the recommendation CSV. Numeric features are min-max scaled, categorical features are one-hot encoded, and the feature groups contribute equally to neighbor distance. Its labels are generated recommendations from that CSV, not clinically validated outcomes.
- **No external analysis service or database:** Profiles are sent only to the local backend for model inference and calculations. The current prototype does not persist user profiles or results.

## Pitch speech

> HealthTwin is an educational digital-health dashboard that helps people make sense of a few important health signals. A user enters details such as age, blood pressure, glucose, cholesterol, activity, and smoking status. HealthTwin calculates basic measurements and uses a saved machine-learning model to show a risk estimate in a clear visual dashboard. The idea is to make health information easier to explore—not to replace medical care. HealthTwin is currently a prototype, and its predictions are not clinically validated.

## Run locally

Open two PowerShell terminals in this folder.

The portable risk model is generated from `model/death_risk_model.pkl`. The local
backend requirements include LightGBM for regenerating and verifying that export;
production inference uses the portable model and does not load the pickle.

To regenerate the portable model after changing the source model:

```powershell
.\.venv313\Scripts\python.exe -m model.export_portable_model
```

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

Profile analysis and recommendation retrieval run locally and do not require an API key. Possible-condition suggestions are no longer part of the dashboard.

## Deploy to Vercel

Push the repository to GitHub, then import it in Vercel with the Vite framework
preset. Vercel builds the frontend and deploys the Python handlers in `api/`.

Use the repository root as the project root. No environment variables are required.
The frontend uses same-origin `/api` requests, so a separate backend URL is not needed.

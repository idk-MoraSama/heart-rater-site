# HealthTwin

HealthTwin is an educational health-dashboard prototype. It accepts a small set of health and lifestyle details and displays a locally generated model score, cohort comparisons, and recommendation examples. It is not a clinical calculator.

## Machine-learning models

- **Risk classifier:** `sklearn.ensemble.RandomForestClassifier`, wrapped in a scikit-learn `Pipeline` with `ColumnTransformer` and `OneHotEncoder` preprocessing. It is trained on the included NHANES linked-mortality reference cohort and saved as `model/death_risk_model_sklearn.joblib`.
- **Recommendation classifier:** `sklearn.neighbors.KNeighborsClassifier` in `model/recommendation_retriever.py`. It uses five neighbors with distance-weighted voting, numeric scaling, and one-hot encoding over the recommendation library.
- No LightGBM inference, LightGBM dependency, or custom LightGBM tree evaluator is used.

The risk target is the observed linked-mortality status (`died`). Follow-up durations vary between records, so this is not a fixed-horizon outcome. The model is a research/educational baseline only and must not be interpreted as an individual's validated probability of future heart disease or death. Its output is not medical advice and must not guide medication or treatment decisions.

## Graphs

All dashboard statistical graphs are generated in Python with **Matplotlib**:
- NHANES cohort-distribution charts, including markers for the user's value and the cohort average.

The React dashboard receives the cohort plots as PNG data URLs from the FastAPI backend. Recharts is no longer used by the dashboard's chart components.

## Project structure

```text
backend/
  main.py                 FastAPI endpoints and analysis response
  charting.py             Matplotlib chart rendering
model/
  train_model.py          scikit-learn training and holdout evaluation
  predictor.py            scikit-learn inference
  recommendation_retriever.py
  death_risk_model_sklearn.joblib
  model_evaluation.json
data/
  nhanes_reference_scores.csv
src/
  components/
    CohortComparisons.jsx  Displays Matplotlib-generated charts
```

## Train or retrain the risk model

From the project root:

```bash
python -m pip install -r backend/requirements.txt
python -m model.train_model
```

The training script prefers `data/processed/nhanes_web_inputs_mortality_2007_2018.csv` when available and otherwise uses the included `data/nhanes_reference_scores.csv`. It uses an 80/20 stratified holdout split to report ROC-AUC, average precision, accuracy, and balanced accuracy, then fits the saved model on the full selected dataset. Metrics are written to `model/model_evaluation.json`.

To refresh the cohort reference scores after training:

```bash
python -m data.score_nhanes
```

This requires the prepared NHANES source file described in `data/README.md`. The included `data/nhanes_reference_scores.csv` already contains the reference cohort and is rescored when this project update is generated.

## Run locally

**Backend**

```bash
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

**Frontend**

```bash
npm install
npm run dev
```

Open the Vite URL (normally `http://localhost:5173`). The frontend sends profile submissions to `/api/analyze`.

## Existing prototype limitations

- The dataset's mortality target has variable follow-up time and has not been converted into a validated fixed-horizon endpoint or survival model.
- The reference dataset is an observational cohort and may not represent every user or population.
- Recommendation labels are synthetic/generated labels from the included recommendation library, not clinician-reviewed outcomes.
- The 3D human illustration is visual only. The heart rate is an illustrative estimate from exercise, smoking, BMI and systolic pressure, not a measurement.

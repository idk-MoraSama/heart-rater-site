# HealthTwin mortality dataset

`prepare_nhanes.py` downloads and cleans the official CDC NHANES 2007-2018 survey modules and joins them to the CDC 2019 public-use linked mortality files.

The final dataset is deliberately compact. It has only the factors collected by the web app that NHANES can represent, two derived measures, and the mortality outcome:

- Inputs: `age`, `gender`, `glucose`, `cholesterol`, `height`, `weight`, `systolic`, `diastolic`, `exercise_days`, and `smoker`
- Derived: `bmi` and `pulse_pressure`
- Outcome: `died` (`1` = died, `0` = survived), `vital_status`, and `follow_up_months`

Family history is not an input: the downloaded NHANES modules have no compatible field.

Only adults eligible for mortality linkage (`ELIGSTAT = 1`) are retained. The outcome comes from `MORTSTAT`; follow-up months from the examination date are included so future modeling can use an appropriate fixed horizon or survival analysis.

Rows outside the web form's accepted numeric ranges are excluded, so every final predictor row can be supplied to the current backend without a validation error.

2007-2018 is used because it is the common period with the full app-compatible questionnaire and lab variables. Earlier cycles are not suitable for this final schema because the required glucose, cholesterol, or comparable activity fields are not consistently present.

## Run

From the project root:

```powershell
C:/Python314/python.exe -m pip install -r data/requirements.txt
C:/Python314/python.exe data/prepare_nhanes.py
```

Use `--force` only to delete all cached `data/raw/` and `data/processed/` files and redownload them from CDC:

```powershell
C:/Python314/python.exe data/prepare_nhanes.py --force
```

## Outputs

- `data/processed/nhanes_web_inputs_mortality_2007_2018.csv`
- `data/processed/nhanes_web_inputs_mortality_report.json`

The dataset is for educational research and prototyping. It is not a validated clinical calculator and must not be connected to user-facing medical predictions without epidemiological review, survey-aware validation, calibration, and expert review.

## Precompute reference model scores

After training the scikit-learn model, run inference once across every cohort row to create the reference file used by the dashboard's age-group comparison charts:

```powershell
python -m data.score_nhanes
```

This writes `data/nhanes_reference_scores.csv`, including each row's model score. The backend loads that file when it starts and filters it to the user's age range (±5 years) when building chart data. The source dataset remains in `data/processed/`.

NHANES public-use ages are top-coded at 80, so exact age-specific comparisons above 80 are unavailable. Model scores and measurements are educational comparisons only, not validated medical predictions.

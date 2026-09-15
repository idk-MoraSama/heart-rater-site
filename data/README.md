# NHANES Cleaning Pipeline

This folder contains a reproducible cleaner for adult NHANES 1999-2018 data joined to the CDC 2019 public-use linked mortality files.

## Source

- CDC NHANES: https://wwwn.cdc.gov/nchs/nhanes/
- CDC public-use linked mortality files: https://www.cdc.gov/nchs/data-linkage/mortality-public.htm
- The pipeline downloads official XPT survey modules and fixed-width mortality files into `data/raw/`.

## Run

From the project root:

```powershell
C:/Python314/python.exe -m pip install -r data/requirements.txt
C:/Python314/python.exe data/prepare_nhanes.py
```

Use `--force` to redownload source files.

## Outputs

- `data/processed/nhanes_adults_1999_2018_clean.csv`: all adult rows after joining and standardization, including missingness.
- `data/processed/nhanes_adults_1999_2018_model_ready.csv`: complete cases across the core predictor fields.
- `data/processed/nhanes_cleaning_report.json`: row counts, death count, columns, and missingness report.

## Cleaning decisions

- Restricts the cohort to adults aged 18 and older.
- Converts NHANES missing-value codes to nulls for modeled variables.
- Averages available blood-pressure readings within each participant.
- Standardizes units and field names across cycles.
- Preserves exam/interview weights, strata, and PSU/cluster identifiers.
- Creates a binary `died` outcome from the public mortality status field.
- Keeps both a missingness-preserving table and a complete-case modeling table.

The dataset is for educational research and prototyping. It must not be used as a clinical calculator without appropriate epidemiological validation, survey-weighted analysis, calibration, and expert review.

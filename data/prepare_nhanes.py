"""Download and clean adult NHANES 1999-2018 with public mortality linkage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "nhanes"
MORTALITY_DIR = ROOT / "data" / "raw" / "mortality"
PROCESSED_DIR = ROOT / "data" / "processed"
BASE_NHANES_URL = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public"
BASE_MORTALITY_URL = "https://ftp.cdc.gov/pub/Health_Statistics/NCHS/datalinkage/linked_mortality"

CYCLES = [
    ("1999-2000", ""),
    ("2001-2002", "B"),
    ("2003-2004", "C"),
    ("2005-2006", "D"),
    ("2007-2008", "E"),
    ("2009-2010", "F"),
    ("2011-2012", "G"),
    ("2013-2014", "H"),
    ("2015-2016", "I"),
    ("2017-2018", "J"),
]

# Some cycles do not contain every optional questionnaire file.
MODULES = ("DEMO", "BMX", "BPX", "GLU", "TCHOL", "SMQ", "PAQ")
CORE_FEATURES = [
    "age_years",
    "sex",
    "height_cm",
    "weight_kg",
    "bmi",
    "systolic_bp",
    "diastolic_bp",
    "glucose_mg_dl",
    "cholesterol_mg_dl",
    "smoking_status",
    "exercise_days_week",
]


def download(url: str, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.suffix.upper() == ".XPT" and destination.exists():
        if not destination.read_bytes()[:12].startswith(b"HEADER RECORD"):
            destination.unlink()
    if destination.exists() and destination.stat().st_size > 0:
        return destination
    with urlopen(url) as response, destination.open("wb") as output:
        output.write(response.read())
    return destination


def nhanes_url(cycle: str, module: str, suffix: str) -> str:
    filename = f"{module}_{suffix}.XPT" if suffix else f"{module}.XPT"
    return f"{BASE_NHANES_URL}/{cycle[:4]}/DataFiles/{filename}"


def load_cycle(cycle: str, suffix: str) -> pd.DataFrame:
    merged = None
    for module in MODULES:
        filename = f"{module}_{suffix}.XPT" if suffix else f"{module}.XPT"
        destination = RAW_DIR / cycle / filename
        try:
            download(nhanes_url(cycle, module, suffix), destination)
            frame = pd.read_sas(destination, format="xport")
        except Exception as error:
            if module in ("GLU", "TCHOL", "PAQ"):
                print(f"Skipping unavailable optional module {cycle}/{filename}: {error}")
                continue
            raise RuntimeError(f"Could not load required module {cycle}/{filename}") from error
        frame.columns = [column.upper() for column in frame.columns]
        merged = frame if merged is None else merged.merge(frame, on="SEQN", how="outer", suffixes=("", f"_{module}"))
    if merged is None:
        raise RuntimeError(f"No NHANES modules loaded for {cycle}")
    merged["cycle"] = cycle
    return merged


def first_existing(frame: pd.DataFrame, columns: list[str]) -> pd.Series:
    for column in columns:
        if column in frame:
            return frame[column]
    return pd.Series(pd.NA, index=frame.index, dtype="object")


def clean_numeric(series: pd.Series) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce")
    return values.mask(values.isin([7, 9, 77, 99, 777, 999, 7777, 9999]))


def read_mortality(cycle: str) -> pd.DataFrame:
    start_year = cycle[:4].replace("-", "")
    end_year = cycle[5:]
    cycle_name = f"{start_year}_{end_year}"
    filename = f"NHANES_{cycle_name}_MORT_2019_PUBLIC.dat"
    destination = MORTALITY_DIR / filename
    download(f"{BASE_MORTALITY_URL}/{filename}", destination)

    # The public-use 2019 file starts with SEQN in columns 1-6 and MORTSTAT in column 7.
    mortality = pd.read_fwf(destination, colspecs=[(0, 6), (6, 7)], names=["SEQN", "MORTSTAT"], dtype=str)
    mortality["SEQN"] = pd.to_numeric(mortality["SEQN"], errors="coerce")
    mortality["mortality_status"] = pd.to_numeric(mortality["MORTSTAT"], errors="coerce")
    mortality["died"] = mortality["mortality_status"].eq(1)
    return mortality[["SEQN", "died", "mortality_status"]]


def standardize(frame: pd.DataFrame) -> pd.DataFrame:
    frame["age_years"] = clean_numeric(first_existing(frame, ["RIDAGEYR"]))
    frame["sex"] = first_existing(frame, ["RIAGENDR"]).map({1: "Male", 2: "Female"})
    frame["height_cm"] = clean_numeric(first_existing(frame, ["BMXHT"]))
    frame["weight_kg"] = clean_numeric(first_existing(frame, ["BMXWT"]))
    frame["bmi"] = clean_numeric(first_existing(frame, ["BMXBMI"]))

    systolic_columns = [column for column in ("BPXSY1", "BPXSY2", "BPXSY3", "BPXSY4") if column in frame]
    diastolic_columns = [column for column in ("BPXDI1", "BPXDI2", "BPXDI3", "BPXDI4") if column in frame]
    frame["systolic_bp"] = frame[systolic_columns].apply(pd.to_numeric, errors="coerce").replace({7: pd.NA, 9: pd.NA}).mean(axis=1) if systolic_columns else pd.NA
    frame["diastolic_bp"] = frame[diastolic_columns].apply(pd.to_numeric, errors="coerce").replace({7: pd.NA, 9: pd.NA}).mean(axis=1) if diastolic_columns else pd.NA
    frame["glucose_mg_dl"] = clean_numeric(first_existing(frame, ["LBXGLU"]))
    frame["cholesterol_mg_dl"] = clean_numeric(first_existing(frame, ["LBXTC"]))

    current_smoker = clean_numeric(first_existing(frame, ["SMQ040"]))
    frame["smoking_status"] = current_smoker.map({1: "Every day", 2: "Some days", 3: "Not at all"}).fillna("Unknown")
    vigorous_days = clean_numeric(first_existing(frame, ["PAQ610"]))
    moderate_days = clean_numeric(first_existing(frame, ["PAQ625"]))
    frame["exercise_days_week"] = vigorous_days.fillna(0).add(moderate_days.fillna(0)).clip(upper=7)

    frame["exam_weight"] = clean_numeric(first_existing(frame, ["WTMEC2YR"]))
    frame["interview_weight"] = clean_numeric(first_existing(frame, ["WTINT2YR"]))
    frame["stratum"] = clean_numeric(first_existing(frame, ["SDMVSTRA"]))
    frame["cluster"] = clean_numeric(first_existing(frame, ["SDMVPSU"]))
    frame["adult"] = frame["age_years"].ge(18)
    return frame


def run() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Redownload source files")
    args = parser.parse_args()
    if args.force:
        for directory in (RAW_DIR, PROCESSED_DIR):
            if directory.exists():
                for path in directory.rglob("*"):
                    if path.is_file():
                        path.unlink()

    cycles = [standardize(load_cycle(cycle, suffix)) for cycle, suffix in CYCLES]
    nhanes = pd.concat(cycles, ignore_index=True)
    mortality = pd.concat([read_mortality(cycle) for cycle, _ in CYCLES], ignore_index=True)
    cleaned = nhanes.merge(mortality, on="SEQN", how="left", validate="one_to_one")
    cleaned = cleaned[cleaned["adult"]].copy()
    cleaned["died"] = cleaned["died"].fillna(False).astype(bool)
    cleaned["complete_case"] = cleaned[CORE_FEATURES].notna().all(axis=1)

    output_columns = ["SEQN", "cycle", *CORE_FEATURES, "exam_weight", "interview_weight", "stratum", "cluster", "died", "mortality_status", "complete_case"]
    output = cleaned[output_columns].sort_values(["cycle", "SEQN"])
    model_ready = output[output["complete_case"]].copy()
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    output.to_csv(PROCESSED_DIR / "nhanes_adults_1999_2018_clean.csv", index=False)
    model_ready.to_csv(PROCESSED_DIR / "nhanes_adults_1999_2018_model_ready.csv", index=False)
    report = {
        "source": "CDC NHANES 1999-2018 + 2019 public-use linked mortality files",
        "adult_rows": int(len(output)),
        "model_ready_rows": int(len(model_ready)),
        "deaths": int(output["died"].sum()),
        "complete_case_rate": float(output["complete_case"].mean()),
        "columns": output_columns,
        "missingness": {column: int(output[column].isna().sum()) for column in output_columns},
    }
    (PROCESSED_DIR / "nhanes_cleaning_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    run()

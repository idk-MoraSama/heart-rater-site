"""Build a compact NHANES mortality dataset that matches the HealthTwin web inputs."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "nhanes"
MORTALITY_DIR = ROOT / "data" / "raw" / "mortality"
PROCESSED_DIR = ROOT / "data" / "processed"
BASE_NHANES_URL = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public"
BASE_MORTALITY_URL = "https://ftp.cdc.gov/pub/Health_Statistics/NCHS/datalinkage/linked_mortality"

# 2007--2018 is the common period with all app-compatible predictor modules,
# including comparable physical-activity questionnaire variables.
CYCLES = [
    ("2007-2008", "E"),
    ("2009-2010", "F"),
    ("2011-2012", "G"),
    ("2013-2014", "H"),
    ("2015-2016", "I"),
    ("2017-2018", "J"),
]
MODULES = ("DEMO", "BMX", "BPX", "GLU", "TCHOL", "SMQ", "PAQ")

# These column names deliberately mirror the web application's ProfileInput.
WEB_INPUT_COLUMNS = [
    "age",
    "gender",
    "glucose",
    "cholesterol",
    "height",
    "weight",
    "systolic",
    "diastolic",
    "exercise_days",
    "smoker",
]
DERIVED_COLUMNS = ["bmi", "pulse_pressure"]
OUTCOME_COLUMNS = ["died", "vital_status", "follow_up_months"]
FINAL_COLUMNS = [*WEB_INPUT_COLUMNS, *DERIVED_COLUMNS, *OUTCOME_COLUMNS]
OUTPUT_FILE = "nhanes_web_inputs_mortality_2007_2018.csv"
REPORT_FILE = "nhanes_web_inputs_mortality_report.json"
XPT_HEADER = b"HEADER RECORD"
WEB_INPUT_RANGES = {
    "age": (18, 90),
    "glucose": (60, 300),
    "cholesterol": (100, 350),
    "height": (120, 220),
    "weight": (30, 200),
    "systolic": (80, 200),
    "diastolic": (50, 130),
    "exercise_days": (0, 7),
}


def download(url: str, destination: Path) -> Path:
    """Download a non-empty source file atomically, reusing valid cached files."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.stat().st_size > 0:
        if destination.suffix.upper() != ".XPT" or destination.read_bytes()[: len(XPT_HEADER)] == XPT_HEADER:
            return destination
        destination.unlink()

    temporary = destination.with_suffix(f"{destination.suffix}.part")
    try:
        with urlopen(url) as response, temporary.open("wb") as output:
            shutil.copyfileobj(response, output)
        if temporary.stat().st_size == 0:
            raise RuntimeError(f"Downloaded an empty file from {url}")
        if destination.suffix.upper() == ".XPT" and temporary.read_bytes()[: len(XPT_HEADER)] != XPT_HEADER:
            raise RuntimeError(f"Downloaded file is not a valid NHANES XPT file: {url}")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def nhanes_url(cycle: str, module: str, suffix: str) -> str:
    return f"{BASE_NHANES_URL}/{cycle[:4]}/DataFiles/{module}_{suffix}.XPT"


def load_cycle(cycle: str, suffix: str) -> pd.DataFrame:
    merged: pd.DataFrame | None = None
    for module in MODULES:
        destination = RAW_DIR / cycle / f"{module}_{suffix}.XPT"
        frame = pd.read_sas(download(nhanes_url(cycle, module, suffix), destination), format="xport")
        frame.columns = [column.upper() for column in frame.columns]
        merged = frame if merged is None else merged.merge(frame, on="SEQN", how="outer", validate="one_to_one")
    if merged is None:
        raise RuntimeError(f"No NHANES modules loaded for {cycle}")
    merged["cycle"] = cycle
    return merged


def first_existing(frame: pd.DataFrame, columns: list[str]) -> pd.Series:
    for column in columns:
        if column in frame:
            return frame[column]
    return pd.Series(pd.NA, index=frame.index, dtype="Float64")


def clean_numeric(series: pd.Series) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce")
    return values.mask(values.isin([7, 9, 77, 99, 777, 999, 7777, 9999]))


def activity_days(frame: pd.DataFrame, participation_column: str, days_column: str) -> pd.Series:
    """Return weekly days, treating an explicit 'No' response as zero, not missing."""
    participated = clean_numeric(first_existing(frame, [participation_column]))
    days = clean_numeric(first_existing(frame, [days_column]))
    return days.mask(participated.eq(2), 0).mask(participated.isna())


def standardized_exercise_days(frame: pd.DataFrame) -> pd.Series:
    # Work and recreation activities are reported separately. A sum may count the
    # same calendar day multiple times, so use the maximum reported weekly count.
    categories = pd.concat(
        [
            activity_days(frame, "PAQ605", "PAQ610"),
            activity_days(frame, "PAQ620", "PAQ625"),
            activity_days(frame, "PAQ650", "PAQ655"),
            activity_days(frame, "PAQ665", "PAQ670"),
        ],
        axis=1,
    )
    return categories.max(axis=1, skipna=True).where(categories.notna().any(axis=1)).clip(upper=7)


def read_mortality(cycle: str) -> pd.DataFrame:
    start_year, end_year = cycle.split("-")
    filename = f"NHANES_{start_year}_{end_year}_MORT_2019_PUBLIC.dat"
    destination = download(f"{BASE_MORTALITY_URL}/{filename}", MORTALITY_DIR / filename)

    # Fixed-width positions in the NCHS 2019 public-use linked mortality file:
    # SEQN 1-6, ELIGSTAT 15, MORTSTAT 16, PERMTH_INT 43-44, PERMTH_EXM 46-47.
    mortality = pd.read_fwf(
        destination,
        colspecs=[(0, 6), (14, 15), (15, 16), (42, 44), (45, 47)],
        names=["SEQN", "eligibility_status", "mortality_status", "follow_up_months_interview", "follow_up_months"],
        dtype=str,
    )
    mortality["SEQN"] = pd.to_numeric(mortality["SEQN"], errors="coerce")
    mortality["eligibility_status"] = pd.to_numeric(mortality["eligibility_status"], errors="coerce")
    mortality["mortality_status"] = pd.to_numeric(mortality["mortality_status"], errors="coerce")
    mortality["follow_up_months"] = pd.to_numeric(mortality["follow_up_months"], errors="coerce")
    mortality = mortality[mortality["eligibility_status"].eq(1)].copy()
    mortality["died"] = mortality["mortality_status"].eq(1).astype("int8")
    mortality["vital_status"] = mortality["died"].map({0: "Survived", 1: "Died"})
    return mortality[["SEQN", "died", "vital_status", "follow_up_months"]]


def standardize(frame: pd.DataFrame) -> pd.DataFrame:
    frame["age"] = clean_numeric(first_existing(frame, ["RIDAGEYR"]))
    frame["gender"] = first_existing(frame, ["RIAGENDR"]).map({1: "Male", 2: "Female"})
    frame["height"] = clean_numeric(first_existing(frame, ["BMXHT"]))
    frame["weight"] = clean_numeric(first_existing(frame, ["BMXWT"]))

    systolic_columns = [column for column in ("BPXSY1", "BPXSY2", "BPXSY3", "BPXSY4") if column in frame]
    diastolic_columns = [column for column in ("BPXDI1", "BPXDI2", "BPXDI3", "BPXDI4") if column in frame]
    frame["systolic"] = frame[systolic_columns].apply(pd.to_numeric, errors="coerce").replace({7: pd.NA, 9: pd.NA}).mean(axis=1)
    frame["diastolic"] = frame[diastolic_columns].apply(pd.to_numeric, errors="coerce").replace({7: pd.NA, 9: pd.NA}).mean(axis=1)
    frame["glucose"] = clean_numeric(first_existing(frame, ["LBXGLU"]))
    frame["cholesterol"] = clean_numeric(first_existing(frame, ["LBXTC"]))

    current_smoker = clean_numeric(first_existing(frame, ["SMQ040"]))
    ever_smoked = clean_numeric(first_existing(frame, ["SMQ020"]))
    frame["smoker"] = current_smoker.map({1: "Smoker", 2: "Smoker", 3: "Non-smoker"})
    frame.loc[ever_smoked.eq(2), "smoker"] = "Non-smoker"
    frame["exercise_days"] = standardized_exercise_days(frame)
    frame["bmi"] = frame["weight"] / (frame["height"] / 100).pow(2)
    frame["pulse_pressure"] = frame["systolic"] - frame["diastolic"]
    return frame


def remove_downloaded_data() -> None:
    for directory in (RAW_DIR.parent, PROCESSED_DIR):
        if directory.exists():
            shutil.rmtree(directory)


def within_web_input_ranges(dataset: pd.DataFrame) -> pd.Series:
    mask = pd.Series(True, index=dataset.index)
    for column, (minimum, maximum) in WEB_INPUT_RANGES.items():
        mask &= dataset[column].between(minimum, maximum)
    return mask


def run() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Delete cached raw/processed data and download fresh source files.")
    args = parser.parse_args()
    if args.force:
        remove_downloaded_data()

    survey = pd.concat([standardize(load_cycle(cycle, suffix)) for cycle, suffix in CYCLES], ignore_index=True)
    mortality = pd.concat([read_mortality(cycle) for cycle, _ in CYCLES], ignore_index=True)
    combined = survey.merge(mortality, on="SEQN", how="inner", validate="one_to_one")
    combined = combined[combined["age"].ge(18)].copy()

    dataset = combined[FINAL_COLUMNS].dropna(subset=WEB_INPUT_COLUMNS + ["follow_up_months"]).copy()
    rows_before_web_range_filter = len(dataset)
    dataset = dataset[within_web_input_ranges(dataset)].copy()
    dataset["died"] = dataset["died"].astype("int8")
    dataset = dataset.sort_values(["age", "gender", "height", "weight"], kind="stable").reset_index(drop=True)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    dataset.to_csv(PROCESSED_DIR / OUTPUT_FILE, index=False)
    report = {
        "source": "CDC NHANES 2007-2018 + 2019 public-use linked mortality files",
        "cycles": [cycle for cycle, _ in CYCLES],
        "output_file": OUTPUT_FILE,
        "rows_after_eligible_adult_join": int(len(combined)),
        "complete_rows_before_web_range_filter": int(rows_before_web_range_filter),
        "dropped_outside_web_input_ranges": int(rows_before_web_range_filter - len(dataset)),
        "final_rows": int(len(dataset)),
        "deaths": int(dataset["died"].sum()),
        "survivors": int((dataset["died"] == 0).sum()),
        "death_rate": float(dataset["died"].mean()),
        "columns": FINAL_COLUMNS,
        "web_input_mapping": {"familyHistory": "Not included: the downloaded NHANES modules do not contain a compatible generic family-history field."},
        "missing_values": {column: int(dataset[column].isna().sum()) for column in FINAL_COLUMNS},
    }
    (PROCESSED_DIR / REPORT_FILE).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    run()

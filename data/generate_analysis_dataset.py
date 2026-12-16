"""Generate resumable, local-model weak labels for the prepared NHANES cohort."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path
from typing import Any, Mapping

import httpx
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "data" / "nhanes_reference_scores.csv"
DEFAULT_OUTPUT = ROOT / "data" / "generated_nhanes_analysis_qwen3_4b.jsonl"
DEFAULT_MODEL = "qwen3:4b"
MODEL_CARD = "https://huggingface.co/Qwen/Qwen3-4B"
MODEL_LICENSE = "Apache-2.0"
PROMPT_VERSION = "2026-11-30-v2"

RECOMMENDATION_CATEGORIES = [
    "physical_activity",
    "smoking",
    "weight",
    "blood_pressure",
    "blood_glucose",
    "cholesterol",
    "routine_care",
    "general",
]
CONDITION_CATEGORIES = [
    "hypertension",
    "dysglycemia",
    "dyslipidemia",
    "obesity",
]

SYSTEM_PROMPT = """You create synthetic educational labels for a health-data research prototype.
You are not a clinician. Do not diagnose, prescribe, infer symptoms, or suggest changing medication.
The experimental model score is not a validated clinical probability; never treat it as one.
Recommend only low-risk general education and routine professional follow-up where appropriate.
Possible conditions are topics to discuss with a qualified professional, never claims that someone
has a condition. Use only supplied measurements. Family history is not available in this dataset.
The dataset's mortality outcomes are intentionally not provided and must not be inferred.
Apply these screening-style thresholds consistently: hypertension discussion only if systolic
pressure is at least 130 mmHg or diastolic pressure is at least 80 mmHg; dysglycemia discussion
only if fasting glucose is at least 100 mg/dL; dyslipidemia discussion only if total cholesterol
is at least 200 mg/dL; obesity discussion only if BMI is at least 30. A BMI of 25-29.9 is not
obesity. Do not describe a value below its threshold as abnormal. A single measurement does not
establish a diagnosis; use cautious language and recommend confirmation with a professional.
Return only the JSON object required by the schema. Do not include reasoning or markdown. /no_think"""

OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "recommendations": {
            "type": "array",
            "minItems": 1,
            "maxItems": 3,
            "items": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "enum": RECOMMENDATION_CATEGORIES},
                    "title": {"type": "string", "maxLength": 120},
                    "description": {"type": "string", "maxLength": 500},
                },
                "required": ["category", "title", "description"],
                "additionalProperties": False,
            },
        },
        "possible_conditions": {
            "type": "object",
            "properties": {
                "conditions": {
                    "type": "array",
                    "maxItems": 3,
                    "items": {
                        "type": "object",
                        "properties": {
                            "category": {"type": "string", "enum": CONDITION_CATEGORIES},
                            "name": {"type": "string", "maxLength": 120},
                            "reason": {"type": "string", "maxLength": 500},
                            "next_step": {"type": "string", "maxLength": 300},
                        },
                        "required": ["category", "name", "reason", "next_step"],
                        "additionalProperties": False,
                    },
                },
            },
            "required": ["conditions"],
            "additionalProperties": False,
        },
    },
    "required": ["recommendations", "possible_conditions"],
    "additionalProperties": False,
}


class GenerationError(RuntimeError):
    """A model response could not be used as a training label."""


def _rounded(value: Any, digits: int = 0) -> int | float:
    rounded = round(float(value), digits)
    return int(rounded) if digits == 0 else rounded


def build_model_input(row: Mapping[str, Any]) -> dict[str, Any]:
    """Select dashboard inputs and calculated results, excluding mortality outcomes."""
    score = float(row["model_score"])
    if score < 30:
        risk_label = "Low risk"
    elif score < 60:
        risk_label = "Moderate risk"
    else:
        risk_label = "High risk"

    return {
        "profile": {
            "age": _rounded(row["age"]),
            "gender": str(row["gender"]),
            "familyHistory": "Not available in the dataset",
            "glucose": _rounded(row["glucose"]),
            "cholesterol": _rounded(row["cholesterol"]),
            "height": _rounded(row["height"], 1),
            "weight": _rounded(row["weight"], 1),
            "systolic": _rounded(row["systolic"], 1),
            "diastolic": _rounded(row["diastolic"], 1),
            "exerciseDays": _rounded(row["exercise_days"]),
            "smoker": str(row["smoker"]),
        },
        "results": {
            "measurements": {
                "bmi": {"value": _rounded(row["bmi"], 1), "unit": "BMI"},
                "bloodPressure": {
                    "systolic": _rounded(row["systolic"], 1),
                    "diastolic": _rounded(row["diastolic"], 1),
                    "unit": "mmHg",
                },
                "glucose": {"value": _rounded(row["glucose"]), "unit": "mg/dL"},
            },
            "risk": {
                "score": _rounded(score, 1),
                "label": risk_label,
                "notice": "Experimental, unvalidated model output; not a medical probability.",
            },
        },
    }


def build_user_prompt(model_input: Mapping[str, Any]) -> str:
    return f"""Review this profile and calculated dashboard result. Generate educational
recommendations and possible conditions that may be worth discussing with a qualified healthcare
professional.

PROFILE:
{json.dumps(model_input["profile"], ensure_ascii=False, separators=(",", ":"))}

RESULTS:
{json.dumps(model_input["results"], ensure_ascii=False, separators=(",", ":"))}

Use these screening-style thresholds consistently. A possible hypertension topic requires systolic
pressure >=130 mmHg or diastolic pressure >=80 mmHg. A possible dysglycemia topic requires fasting
glucose >=100 mg/dL. A possible dyslipidemia topic requires total cholesterol >=200 mg/dL. A
possible obesity topic requires BMI >=30; BMI 25-29.9 is not obesity. Do not call values below
these thresholds abnormal. These measurements alone cannot establish a diagnosis.

Return 1-3 short, practical recommendations. Every recommendation must use exactly one category:
{", ".join(RECOMMENDATION_CATEGORIES)}. Categories are stable training labels; descriptions should
be specific to the supplied measurements, brief, non-prescriptive, and not claim a health outcome.

Return zero to three possible discussion topics, only when supported by the supplied measurements.
Use exactly one category from {", ".join(CONDITION_CATEGORIES)} for each. State the measurement-based
reason and a cautious next step such as discussing it with a healthcare professional. Do not call a
topic a diagnosis. Do not assign any probability, percentage, confidence, or severity score.

Return only JSON matching the provided schema."""


def validate_analysis(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != {"recommendations", "possible_conditions"}:
        raise GenerationError("Output must contain recommendations and possible_conditions only.")

    recommendations = value["recommendations"]
    if not isinstance(recommendations, list) or not 1 <= len(recommendations) <= 3:
        raise GenerationError("Expected 1-3 recommendations.")
    for recommendation in recommendations:
        if not isinstance(recommendation, dict) or set(recommendation) != {
            "category", "title", "description",
        }:
            raise GenerationError("A recommendation has an invalid shape.")
        if recommendation["category"] not in RECOMMENDATION_CATEGORIES:
            raise GenerationError("A recommendation has an unknown category.")
        if not (
            isinstance(recommendation["title"], str)
            and 0 < len(recommendation["title"].strip()) <= 120
            and isinstance(recommendation["description"], str)
            and 0 < len(recommendation["description"].strip()) <= 500
        ):
            raise GenerationError("A recommendation has an empty or overlong text field.")

    possible_conditions = value["possible_conditions"]
    if not isinstance(possible_conditions, dict) or set(possible_conditions) != {"conditions"}:
        raise GenerationError("Possible conditions has an invalid shape.")
    conditions = possible_conditions["conditions"]
    if not isinstance(conditions, list) or len(conditions) > 3:
        raise GenerationError("Expected zero to three possible conditions.")
    for condition in conditions:
        if not isinstance(condition, dict) or set(condition) != {
            "category", "name", "reason", "next_step",
        }:
            raise GenerationError("A possible condition has an invalid shape.")
        if condition["category"] not in CONDITION_CATEGORIES:
            raise GenerationError("A possible condition has an unknown category.")
        if not (
            isinstance(condition["name"], str)
            and 0 < len(condition["name"].strip()) <= 120
            and isinstance(condition["reason"], str)
            and 0 < len(condition["reason"].strip()) <= 500
            and isinstance(condition["next_step"], str)
            and 0 < len(condition["next_step"].strip()) <= 300
        ):
            raise GenerationError("A possible condition has an empty or overlong text field.")

    return value


def filter_unsupported_conditions(
    analysis: dict[str, Any],
    model_input: Mapping[str, Any],
) -> dict[str, Any]:
    """Remove condition topics that do not meet their supplied measurement threshold."""
    profile = model_input["profile"]
    measurements = model_input["results"]["measurements"]
    bmi = float(measurements["bmi"]["value"])
    glucose = float(measurements["glucose"]["value"])
    cholesterol = float(profile["cholesterol"])
    systolic = float(measurements["bloodPressure"]["systolic"])
    diastolic = float(measurements["bloodPressure"]["diastolic"])
    supported = {
        "hypertension": systolic >= 130 or diastolic >= 80,
        "dysglycemia": glucose >= 100,
        "dyslipidemia": cholesterol >= 200,
        "obesity": bmi >= 30,
    }
    conditions = analysis["possible_conditions"]["conditions"]
    analysis["possible_conditions"]["conditions"] = [
        condition for condition in conditions if supported[condition["category"]]
    ]
    return analysis


def _generate_one(
    client: httpx.Client,
    model: str,
    model_input: Mapping[str, Any],
    timeout: float,
) -> dict[str, Any]:
    response = client.post(
        "/api/chat",
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(model_input)},
            ],
            "format": OUTPUT_SCHEMA,
            "stream": False,
            "think": False,
            "keep_alive": "30m",
            "options": {
                "temperature": 0,
                "seed": 42,
                "num_ctx": 4096,
                "num_predict": 500,
            },
        },
        timeout=timeout,
    )
    response.raise_for_status()
    payload = response.json()
    content = payload.get("message", {}).get("content", "")
    try:
        analysis = validate_analysis(json.loads(content))
        return filter_unsupported_conditions(analysis, model_input)
    except (json.JSONDecodeError, GenerationError) as error:
        raise GenerationError(str(error)) from error


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_completed(
    output_path: Path,
    source_sha256: str,
    model: str,
    model_digest: str,
) -> dict[str, dict[str, Any]]:
    completed: dict[str, dict[str, Any]] = {}
    if not output_path.exists():
        return completed

    with output_path.open(encoding="utf-8") as output:
        for line_number, line in enumerate(output, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON at {output_path}:{line_number}; preserve the file and repair "
                    "the incomplete record before resuming."
                ) from error
            if record.get("prompt_version") != PROMPT_VERSION:
                raise ValueError("Existing output was generated with a different prompt version; choose a new output file.")
            if (
                record.get("model") != model
                or record.get("model_digest") != model_digest
                or record.get("source_sha256") != source_sha256
            ):
                raise ValueError("Existing output uses a different model or source dataset; choose a new output file.")
            record_id = record.get("record_id")
            if not isinstance(record_id, str):
                raise ValueError(f"Missing record_id at {output_path}:{line_number}.")
            if record_id in completed and completed[record_id].get("status") == "ok":
                raise ValueError(f"Duplicate successful record_id at {output_path}:{line_number}.")
            completed[record_id] = record
    return completed


def _check_server(client: httpx.Client, model: str) -> str:
    try:
        response = client.get("/api/tags", timeout=10)
        response.raise_for_status()
        models = response.json().get("models", [])
    except (httpx.HTTPError, ValueError) as error:
        raise RuntimeError(
            "Ollama is not responding at the configured URL. Start Ollama and try again."
        ) from error

    model_entry = next((entry for entry in models if entry.get("name") == model), None)
    if model_entry is None:
        raise RuntimeError(
            f"Model {model!r} is not available in Ollama. Pull it first with `ollama pull {model}`."
        )
    digest = model_entry.get("digest")
    if not isinstance(digest, str) or not digest:
        raise RuntimeError(f"Ollama did not provide a digest for model {model!r}.")
    return digest


def generate_dataset(
    source_path: Path,
    output_path: Path,
    model: str,
    base_url: str,
    limit: int | None = None,
    timeout: float = 180,
    retry_count: int = 2,
) -> tuple[int, int]:
    if not source_path.is_file():
        raise FileNotFoundError(f"Input dataset does not exist: {source_path}")
    source_sha256 = _sha256(source_path)
    cohort = pd.read_csv(source_path)
    required = {
        "age", "gender", "glucose", "cholesterol", "height", "weight", "systolic",
        "diastolic", "exercise_days", "smoker", "bmi", "pulse_pressure", "model_score",
    }
    missing = required.difference(cohort.columns)
    if missing:
        raise ValueError(f"Input dataset is missing required columns: {sorted(missing)}")
    if cohort.empty:
        raise ValueError(f"Input dataset contains no records: {source_path}")

    if limit is not None:
        if limit < 1:
            raise ValueError("--limit must be at least one.")
        cohort = cohort.head(limit)

    client = httpx.Client(base_url=base_url.rstrip("/"))
    try:
        model_digest = _check_server(client, model)
        completed = _load_completed(output_path, source_sha256, model, model_digest)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        succeeded = sum(record.get("status") == "ok" for record in completed.values())
        failed = sum(record.get("status") != "ok" for record in completed.values())
        pending = [
            (index, row)
            for index, (_, row) in enumerate(cohort.iterrows(), start=1)
            if completed.get(f"nhanes-{index:05d}", {}).get("status") != "ok"
        ]
        total = len(cohort)
        print(
            f"Model: {model} | Source records: {total} | Already complete: {succeeded} | "
            f"To generate/retry: {len(pending)}",
            flush=True,
        )
        started = time.monotonic()

        with output_path.open("a", encoding="utf-8", newline="\n") as output:
            for completed_count, (index, row) in enumerate(pending, start=1):
                record_id = f"nhanes-{index:05d}"
                model_input = build_model_input(row)
                analysis = None
                error_message = ""
                for attempt in range(retry_count + 1):
                    try:
                        analysis = _generate_one(client, model, model_input, timeout)
                        break
                    except GenerationError as error:
                        error_message = str(error)
                    except httpx.ConnectError as error:
                        raise RuntimeError(
                            f"Ollama disconnected while generating {record_id}; progress is saved "
                            f"in {output_path} and the command can be resumed."
                        ) from error
                    except httpx.HTTPError as error:
                        error_message = f"Ollama request failed: {error}"
                        if attempt == retry_count:
                            raise RuntimeError(
                                f"Ollama request failed for {record_id}; progress is saved in "
                                f"{output_path}. Resume after resolving the error."
                            ) from error

                record = {
                    "record_id": record_id,
                    "source_dataset": source_path.name,
                    "source_sha256": source_sha256,
                    "model": model,
                    "model_digest": model_digest,
                    "model_license": MODEL_LICENSE,
                    "model_card": MODEL_CARD,
                    "prompt_version": PROMPT_VERSION,
                    "label_type": "synthetic_weak_label_not_clinical_ground_truth",
                    "status": "ok" if analysis is not None else "failed",
                    "input": model_input,
                    "analysis": analysis,
                }
                if analysis is None:
                    record["error"] = error_message
                    failed += 1
                else:
                    succeeded += 1
                output.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
                output.flush()

                if completed_count % 10 == 0 or completed_count == len(pending):
                    elapsed = time.monotonic() - started
                    rate = completed_count / elapsed if elapsed else 0
                    remaining = (len(pending) - completed_count) / rate if rate else 0
                    print(
                        f"Processed {completed_count}/{len(pending)} this run | "
                        f"ok={succeeded} failed={failed} | {rate * 60:.1f} rows/min | "
                        f"ETA {remaining / 60:.1f} min",
                        flush=True,
                    )

        return succeeded, failed
    finally:
        client.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--base-url", default="http://127.0.0.1:11434")
    parser.add_argument("--limit", type=int, help="Generate only the first N records (for a smoke test).")
    parser.add_argument("--timeout", type=float, default=180, help="Per-record Ollama request timeout in seconds.")
    parser.add_argument("--retries", type=int, default=2, help="Retries after invalid JSON or a transient request error.")
    args = parser.parse_args()
    if args.retries < 0:
        parser.error("--retries must be zero or greater.")
    if args.timeout <= 0:
        parser.error("--timeout must be greater than zero.")

    succeeded, failed = generate_dataset(
        source_path=args.source.resolve(),
        output_path=args.output.resolve(),
        model=args.model,
        base_url=args.base_url,
        limit=args.limit,
        timeout=args.timeout,
        retry_count=args.retries,
    )
    print(f"Finished: {succeeded} successful labels, {failed} failed records.")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

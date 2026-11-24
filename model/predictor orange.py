
from pathlib import Path
import pickle
import Orange

MODEL_PATH = Path(__file__).with_name("death_risk_model.pkcls")

with open(MODEL_PATH, "rb") as f:
    model = pickle.load(f)

FEATURES = [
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
    "bmi",
    "pulse_pressure"
]


def predict_risk(data):
    domain = getattr(model, "original_domain", model.domain)

    row = []

    for var in domain.attributes:
        value = data[var.name]

        if value is None:
            row.append(None)
        elif var.is_discrete:
            row.append(float(var.values.index(str(value))))
        elif var.is_continuous:
            row.append(float(value))
        else:
            row.append(str(value))

    # Unknown target and metadata values
    row.extend([None] * len(domain.class_vars))
    row.extend([None] * len(domain.metas))

    table = Orange.data.Table.from_list(domain, [row])

    probabilities = model(
        table,
        ret=Orange.base.Model.Probs
    )

    # Find the probability belonging to died = 1
    target = model.domain.class_var
    positive_index = target.values.index("1")

    score = float(probabilities[0][positive_index])

    return score

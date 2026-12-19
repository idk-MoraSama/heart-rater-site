import gzip
import json
import math
from pathlib import Path

import pandas as pd
from pandas import DataFrame

with gzip.open(Path(__file__).with_name("death_risk_model.json.gz"), "rt", encoding="utf-8") as model_file:
    model = json.load(model_file)

FEATURES = model["feature_names"]
CATEGORICAL_FEATURES = {
    feature: categories
    for feature, categories in zip(
        model["portable_inference"]["categorical_features"],
        model["portable_inference"]["categorical_values"],
    )
}


def _tree_leaf(tree: dict, values: list[float]) -> float:
    node = tree
    while "leaf_value" not in node:
        value = values[node["split_feature"]]
        if math.isnan(value):
            go_left = node["default_left"]
        elif node["decision_type"] == "<=":
            go_left = value <= float(node["threshold"])
        elif node["decision_type"] == "==":
            categories = (int(category) for category in node["threshold"].split("||"))
            go_left = int(value) in categories
        else:
            raise ValueError(f"Unsupported model split: {node['decision_type']}")
        node = node["left_child"] if go_left else node["right_child"]
    return float(node["leaf_value"])


def _predict_row(row: dict) -> float:
    values = []
    for feature in FEATURES:
        value = row[feature]
        if feature in CATEGORICAL_FEATURES:
            categories = CATEGORICAL_FEATURES[feature]
            value = categories.index(value) if value in categories else -1
        values.append(float(value) if value is not None else math.nan)

    raw_score = sum(
        _tree_leaf(tree["tree_structure"], values)
        for tree in model["tree_info"]
    )
    sigmoid = float(model["portable_inference"]["sigmoid"])
    scaled_score = raw_score * sigmoid
    if scaled_score >= 0:
        return 1.0 / (1.0 + math.exp(-scaled_score))
    exp_score = math.exp(scaled_score)
    return exp_score / (1.0 + exp_score)

def predict_risks(data: DataFrame) -> list[float]:
    rows = data.loc[:, FEATURES].to_dict(orient="records")
    return [_predict_row(row) for row in rows]


def predict_risk(data: dict) -> float:
    return predict_risks(pd.DataFrame([data]))[0]
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


NUMERIC_FEATURES = [
    "source_quality", "stage_strength", "followup_count",
    "engagement_level", "lead_age_days", "activity_age_days",
    "has_quotation", "quote_value", "is_qualified", "is_service_lead",
]

CATEGORICAL_FEATURES = ["lead_type"]


def train_lead_scoring_model(feature_records, outcomes):
    if not feature_records or len(feature_records) != len(outcomes):
        raise ValueError("Training features and outcomes must have equal non-zero lengths.")

    if len(set(outcomes)) < 2:
        raise ValueError("Both outcome classes are required.")

    X = pd.DataFrame(feature_records)

    preprocessor = ColumnTransformer([
        ("numeric", SimpleImputer(strategy="median"), NUMERIC_FEATURES),
        ("categorical", Pipeline([
            ("imputer", SimpleImputer(strategy="constant", fill_value="unknown")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]), CATEGORICAL_FEATURES),
    ])

    model = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", RandomForestClassifier(
            n_estimators=200,
            max_depth=8,
            min_samples_leaf=3,
            class_weight="balanced",
            random_state=42,
        )),
    ])

    model.fit(X, outcomes)
    return model


def predict_lead_scores(model, feature_records):
    if not feature_records:
        return []

    X = pd.DataFrame(feature_records)
    probabilities = model.predict_proba(X)

    classes = list(model.named_steps["classifier"].classes_)

    if 1 not in classes:
        raise ValueError("Model does not contain the positive class.")

    index = classes.index(1)

    return [
        round(float(row[index]) * 100, 2)
        for row in probabilities
    ]

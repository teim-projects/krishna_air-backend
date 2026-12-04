
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_DIR = BASE_DIR / "ml_models"
MODEL_PATH = MODEL_DIR / "churn_logistic_regression.joblib"

FEATURE_COLUMNS = [
    "invoice_count",
    "total_revenue",
    "average_invoice_value",
    "days_since_last_invoice",
    "has_invoice",
    "amc_count",
    "active_amc_count",
    "service_record_count",
    "active_service_count",
    "lead_count",
    "open_lead_count",
    "in_process_lead_count",
    "closed_lead_count",
    "quotation_count",
]

# Conservative initial safeguards.
MINIMUM_TOTAL_SAMPLES = 30
MINIMUM_CLASS_SAMPLES = 10

MODEL_VERSION = "logistic_regression_v1"


# --------------------------------------------------
# MODEL STATUS
# --------------------------------------------------

def get_model_status():
    """
    Report whether a trained churn model is available.
    Never generate predictions without a trained model.
    """

    if not MODEL_PATH.exists():
        return {
            "model_ready": False,
            "model_name": "Logistic Regression",
            "model_version": MODEL_VERSION,
            "status": "model_not_ready",
            "message": (
                "No trained churn model is available. "
                "Genuine labelled customer history is required."
            ),
        }

    try:
        model_data = joblib.load(MODEL_PATH)

        if model_data.get("feature_columns") != FEATURE_COLUMNS:
            raise ValueError("Model feature schema does not match.")

        return {
            "model_ready": True,
            "model_name": "Logistic Regression",
            "model_version": model_data.get(
                "model_version", MODEL_VERSION
            ),
            "status": "ready",
            "message": "Trained churn model is available.",
        }

    except Exception as error:
        return {
            "model_ready": False,
            "model_name": "Logistic Regression",
            "model_version": MODEL_VERSION,
            "status": "model_unavailable",
            "message": str(error),
        }


# --------------------------------------------------
# TRAINING
# --------------------------------------------------

def train_churn_model(labelled_data_path):
    """
    Train only on genuine labelled customer snapshots.

    Required target column:
        churned: 1 = confirmed churn
                 0 = confirmed retained

    Customer IDs and snapshot dates are not model features.
    """

    data_path = Path(labelled_data_path)

    if not data_path.exists():
        raise FileNotFoundError(
            f"Training dataset not found: {data_path}"
        )

    data = pd.read_csv(data_path)

    required_columns = FEATURE_COLUMNS + ["churned"]

    missing = [
        column for column in required_columns
        if column not in data.columns
    ]

    if missing:
        raise ValueError(
            f"Missing training columns: {missing}"
        )

    if data.empty:
        raise ValueError("Training dataset is empty.")

    data = data[required_columns].copy()

    data = data.replace([np.inf, -np.inf], np.nan)

    if data.isnull().any().any():
        raise ValueError(
            "Training data contains missing or invalid values."
        )

    if not data["churned"].isin([0, 1]).all():
        raise ValueError(
            "The churned target must contain only 0 and 1."
        )

    class_counts = data["churned"].value_counts()

    if len(class_counts) != 2:
        raise ValueError(
            "Both churned and retained examples are required."
        )

    if len(data) < MINIMUM_TOTAL_SAMPLES:
        raise ValueError(
            f"At least {MINIMUM_TOTAL_SAMPLES} labelled "
            "observations are required."
        )

    if class_counts.min() < MINIMUM_CLASS_SAMPLES:
        raise ValueError(
            f"At least {MINIMUM_CLASS_SAMPLES} examples "
            "from each class are required."
        )

    X = data[FEATURE_COLUMNS]
    y = data["churned"].astype(int)

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        (
            "classifier",
            LogisticRegression(
                max_iter=1000,
                random_state=42,
            ),
        ),
    ])

    pipeline.fit(X, y)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump(
        {
            "model": pipeline,
            "feature_columns": FEATURE_COLUMNS,
            "model_version": MODEL_VERSION,
            "training_samples": len(data),
            "class_counts": class_counts.to_dict(),
        },
        MODEL_PATH,
    )

    return {
        "status": "trained",
        "model_name": "Logistic Regression",
        "training_samples": len(data),
        "class_counts": class_counts.to_dict(),
        "model_path": str(MODEL_PATH),
    }


# --------------------------------------------------
# PREDICTION
# --------------------------------------------------

def predict_churn(features):
    """
    Return a probability only when a valid trained model exists.
    """

    model_status = get_model_status()

    if not model_status["model_ready"]:
        return {
            "model_ready": False,
            "status": model_status["status"],
            "churn_probability": None,
            "churn_risk": "Model Not Ready",
            "reason_codes": [],
            "message": model_status["message"],
        }

    model_data = joblib.load(MODEL_PATH)
    model = model_data["model"]

    feature_values = {
        column: features[column]
        for column in FEATURE_COLUMNS
    }

    X = pd.DataFrame([feature_values], columns=FEATURE_COLUMNS)

    probability = float(model.predict_proba(X)[0][
        list(model.classes_).index(1)
    ])

    # These are provisional display bands, not calibrated
    # business thresholds. Validate before enabling predictions.
    if probability < 0.30:
        risk = "Low"
    elif probability < 0.60:
        risk = "Medium"
    else:
        risk = "High"

    # Coefficient-based contributions for Logistic Regression.
    scaler = model.named_steps["scaler"]
    classifier = model.named_steps["classifier"]

    scaled_values = scaler.transform(X)[0]
    contributions = (
        scaled_values * classifier.coef_[0]
    )

    reason_codes = []

    for index, contribution in enumerate(contributions):
        if contribution > 0:
            reason_codes.append({
                "feature": FEATURE_COLUMNS[index],
                "contribution": float(contribution),
                "direction": "increases_churn_risk",
            })

    reason_codes.sort(
        key=lambda item: item["contribution"],
        reverse=True,
    )

    return {
        "model_ready": True,
        "status": "prediction_available",
        "churn_probability": round(probability, 4),
        "churn_risk": risk,
        "reason_codes": reason_codes[:3],
        "message": "Prediction generated by Logistic Regression.",
    }

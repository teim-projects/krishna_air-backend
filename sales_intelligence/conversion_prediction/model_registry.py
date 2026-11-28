"""Load only explicitly approved production conversion models."""

import os
from pathlib import Path

import joblib


DEFAULT_MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "artifacts"
    / "lead_conversion_model.joblib"
)


def get_production_model_path():
    configured_path = os.environ.get(
        "LEAD_CONVERSION_MODEL_PATH"
    )

    if configured_path:
        return Path(configured_path)

    return DEFAULT_MODEL_PATH


def load_approved_production_model():
    """
    Return the saved production artifact, or None if unavailable.

    Only trusted local model artifacts should be loaded because
    joblib files use Python object deserialization.
    """

    model_path = get_production_model_path()

    if not model_path.is_file():
        return None

    artifact = joblib.load(model_path)

    if not isinstance(artifact, dict):
        raise ValueError("Invalid production model artifact.")

    if artifact.get("model_type") != "production" or artifact.get("approved") is not True:
        raise ValueError(
            "Model artifact is not explicitly approved production data."
        )

    if artifact.get("model") is None:
        raise ValueError("Production artifact contains no model.")

    return artifact

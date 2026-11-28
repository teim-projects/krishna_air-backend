"""
Production-only conversion model training.

Requires verified historical outcomes and point-in-time
feature snapshots. Never imports synthetic development data.
"""

from datetime import date, datetime, timezone
from pathlib import Path

import joblib

from .feature_builder import build_conversion_features
from .target_builder import build_conversion_target
from .model import (
    train_conversion_model,
    evaluate_conversion_model,
)


MINIMUM_PRODUCTION_RECORDS = 50


def _parse_date(value, field_name):
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            pass

    raise ValueError(
        f"Invalid or missing {field_name}."
    )


def train_production_conversion_model(
    feature_records,
    outcome_records,
    test_fraction=0.20,
    minimum_records=MINIMUM_PRODUCTION_RECORDS,
):
    """
    Train only from explicitly verified historical outcomes.

    Each feature record must contain:
        lead_id
        feature_as_of

    feature_as_of must represent the date when the
    feature snapshot was actually captured.

    Each outcome record must contain:
        lead_id
        converted: True/False
        verified: True
        outcome_date
    """

    if not 0 < test_fraction < 0.5:
        raise ValueError("Invalid test fraction.")

    if not feature_records or not outcome_records:
        raise ValueError(
            "Production training data cannot be empty."
        )

    feature_map = {}

    for record in feature_records:
        lead_id = record.get("lead_id")

        if lead_id is None or lead_id in feature_map:
            raise ValueError(
                "Every feature record needs a unique lead_id."
            )

        feature_map[lead_id] = record

    outcome_map = {}

    for record in outcome_records:
        lead_id = record.get("lead_id")

        if lead_id is None or lead_id in outcome_map:
            raise ValueError(
                "Every outcome needs a unique lead_id."
            )

        if record.get("verified") is not True:
            raise ValueError(
                f"Lead {lead_id} has an unverified outcome."
            )

        outcome_date = _parse_date(
            record.get("outcome_date"),
            "outcome_date",
        )

        converted = record.get("converted")

        if not isinstance(converted, (bool, int)):
            raise ValueError(
                f"Invalid outcome for lead {lead_id}."
            )

        if converted not in (True, False, 0, 1):
            raise ValueError(
                f"Invalid conversion label for lead {lead_id}."
            )

        outcome_map[lead_id] = {
            "converted": bool(converted),
            "outcome_date": outcome_date,
        }

    if set(feature_map) != set(outcome_map):
        raise ValueError(
            "Feature and verified outcome lead IDs must match exactly."
        )

    records = []

    for lead_id, feature_record in feature_map.items():
        feature_date = _parse_date(
            feature_record.get("feature_as_of"),
            "feature_as_of",
        )

        outcome = outcome_map[lead_id]

        if outcome["outcome_date"] <= feature_date:
            raise ValueError(
                f"Lead {lead_id}: outcome must occur after "
                "the feature snapshot date."
            )

        records.append({
            "lead_id": lead_id,
            "feature_date": feature_date,
            "features": feature_record,
            "converted": outcome["converted"],
        })

    records.sort(key=lambda row: row["feature_date"])

    if len(records) < minimum_records:
        raise ValueError(
            f"Insufficient verified records: {len(records)}. "
            f"Minimum required: {minimum_records}."
        )

    split_index = int(
        len(records) * (1 - test_fraction)
    )

    train_records = records[:split_index]
    test_records = records[split_index:]

    if len(test_records) < 10:
        raise ValueError(
            "At least 10 chronological test records are required."
        )

    train_targets = [
        int(row["converted"]) for row in train_records
    ]

    test_targets = [
        int(row["converted"]) for row in test_records
    ]

    if len(set(train_targets)) != 2:
        raise ValueError(
            "Training period must contain both outcome classes."
        )

    if len(set(test_targets)) != 2:
        raise ValueError(
            "Test period must contain both outcome classes."
        )

    train_features = build_conversion_features([
        row["features"] for row in train_records
    ])

    test_features = build_conversion_features([
        row["features"] for row in test_records
    ])

    model = train_conversion_model(
        train_features,
        train_targets,
    )

    metrics = evaluate_conversion_model(
        model,
        test_features,
        test_targets,
    )

    return {
        "model": model,
        "metrics": metrics,
        "training_records": len(train_records),
        "testing_records": len(test_records),
        "verified_records": len(records),
        "training_converted": sum(train_targets),
        "testing_converted": sum(test_targets),
        "training_period": [
            str(train_records[0]["feature_date"]),
            str(train_records[-1]["feature_date"]),
        ],
        "testing_period": [
            str(test_records[0]["feature_date"]),
            str(test_records[-1]["feature_date"]),
        ],
        "validation": "chronological_holdout",
        "approval_required": True,
        "saved": False,
    }


def save_approved_production_model(
    model,
    metrics,
    destination,
    approved=False,
):
    """
    Save only after explicit model approval.
    """

    if approved is not True:
        raise ValueError(
            "Explicit production model approval is required."
        )

    destination = Path(destination)
    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump({
        "model": model,
        "model_type": "production",
        "approved": True,
        "metrics": metrics,
        "saved_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }, destination)

    return str(destination)

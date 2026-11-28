import tempfile
import unittest
from pathlib import Path

from sales_intelligence.conversion_prediction.production_training import (
    train_production_conversion_model,
    save_approved_production_model,
)


def make_feature(lead_id, snapshot="2026-01-01"):
    return {
        "lead_id": lead_id,
        "feature_as_of": snapshot,
    }


def make_outcome(lead_id, converted=True, verified=True, outcome_date="2026-02-01"):
    return {
        "lead_id": lead_id,
        "converted": converted,
        "verified": verified,
        "outcome_date": outcome_date,
    }


class ProductionConversionTrainingTests(unittest.TestCase):

    def test_rejects_empty_training_data(self):
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            train_production_conversion_model([], [])

    def test_rejects_unverified_outcomes(self):
        with self.assertRaisesRegex(ValueError, "unverified"):
            train_production_conversion_model(
                [make_feature(1)],
                [make_outcome(1, verified=False)],
            )

    def test_rejects_insufficient_verified_records(self):
        with self.assertRaisesRegex(ValueError, "Insufficient verified records"):
            train_production_conversion_model(
                [make_feature(1)],
                [make_outcome(1)],
                minimum_records=50,
            )

    def test_rejects_mismatched_lead_ids(self):
        with self.assertRaisesRegex(ValueError, "must match exactly"):
            train_production_conversion_model(
                [make_feature(1)],
                [make_outcome(2)],
            )

    def test_rejects_outcome_before_or_on_snapshot_date(self):
        with self.assertRaisesRegex(ValueError, "outcome must occur after"):
            train_production_conversion_model(
                [make_feature(1, snapshot="2026-02-01")],
                [make_outcome(1, outcome_date="2026-02-01")],
            )

    def test_rejects_invalid_test_fraction(self):
        with self.assertRaisesRegex(ValueError, "Invalid test fraction"):
            train_production_conversion_model(
                [make_feature(1)],
                [make_outcome(1)],
                test_fraction=0.5,
            )

    def test_requires_explicit_approval_before_saving(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "production_model.joblib"

            with self.assertRaisesRegex(ValueError, "approval is required"):
                save_approved_production_model(
                    model=object(),
                    metrics={},
                    destination=destination,
                    approved=False,
                )

            self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()

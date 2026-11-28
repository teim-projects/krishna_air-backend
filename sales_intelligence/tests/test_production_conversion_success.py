import unittest
from datetime import date, timedelta

from sales_intelligence.conversion_prediction.production_training import (
    train_production_conversion_model,
)


class ProductionConversionSuccessTests(unittest.TestCase):

    def test_trains_with_verified_historical_records(self):
        features = []
        outcomes = []

        start_date = date(2026, 1, 1)

        for i in range(60):
            snapshot_date = start_date + timedelta(days=i)

            features.append({
                "lead_id": i + 1,
                "feature_as_of": snapshot_date.isoformat(),
                "source_quality": 0.3 + (i % 4) * 0.2,
                "stage_strength": 0.2 + (i % 3) * 0.3,
                "followup_count": i % 5,
                "engagement_level": 0.2 + (i % 4) * 0.2,
                "lead_age_days": 5 + i,
                "activity_age_days": i % 15,
                "has_quotation": i % 2 == 0,
                "quote_value": 10000 + i * 5000,
                "is_qualified": i % 2 == 0,
                "is_service_lead": i % 3 == 0,
                "lead_type": "service" if i % 3 == 0 else "product",
            })

            outcomes.append({
                "lead_id": i + 1,
                "converted": i % 2 == 0,
                "verified": True,
                "outcome_date": (
                    snapshot_date + timedelta(days=1)
                ).isoformat(),
            })

        result = train_production_conversion_model(
            features,
            outcomes,
        )

        self.assertIsNotNone(result["model"])
        self.assertEqual(result["verified_records"], 60)
        self.assertEqual(result["training_records"], 48)
        self.assertEqual(result["testing_records"], 12)
        self.assertEqual(
            result["validation"],
            "chronological_holdout",
        )
        self.assertTrue(result["approval_required"])
        self.assertFalse(result["saved"])
        self.assertIn("accuracy", result["metrics"])


if __name__ == "__main__":
    unittest.main()

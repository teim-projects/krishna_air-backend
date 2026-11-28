import unittest

from sales_intelligence.conversion_prediction.model import (
    train_conversion_model,
    predict_conversion_probability,
    predict_conversion,
)


def make_features(index):
    return {
        "lead_id": index + 1,
        "source_quality": 0.3 + (index % 4) * 0.2,
        "stage_strength": 0.2 + (index % 3) * 0.3,
        "followup_count": index % 5,
        "engagement_level": 0.2 + (index % 4) * 0.2,
        "lead_age_days": 5 + index * 2,
        "activity_age_days": index % 15,
        "has_quotation": index % 2 == 0,
        "quote_value": 10000 + index * 5000,
        "is_qualified": index % 2 == 0,
        "is_service_lead": index % 3 == 0,
        "lead_type": "service" if index % 3 == 0 else "product",
    }


class LeadConversionModelTests(unittest.TestCase):

    def setUp(self):
        self.features = [make_features(i) for i in range(30)]
        self.targets = [1 if i % 2 == 0 else 0 for i in range(30)]
        self.model = train_conversion_model(self.features, self.targets)

    def test_model_trains_successfully(self):
        self.assertIsNotNone(self.model)

    def test_probabilities_are_between_zero_and_one(self):
        probabilities = predict_conversion_probability(
            self.model, self.features[:5]
        )

        self.assertEqual(len(probabilities), 5)
        for probability in probabilities:
            self.assertGreaterEqual(probability, 0)
            self.assertLessEqual(probability, 1)

    def test_predictions_are_binary(self):
        predictions = predict_conversion(self.model, self.features[:5])

        self.assertEqual(len(predictions), 5)
        self.assertTrue(all(value in (0, 1) for value in predictions))

    def test_model_handles_missing_feature_values(self):
        record = make_features(31)
        record["source_quality"] = None
        record["lead_type"] = None

        probabilities = predict_conversion_probability(
            self.model, [record]
        )

        self.assertEqual(len(probabilities), 1)
        self.assertGreaterEqual(probabilities[0], 0)
        self.assertLessEqual(probabilities[0], 1)

    def test_training_rejects_single_class_targets(self):
        with self.assertRaises(ValueError):
            train_conversion_model(
                self.features,
                [1] * len(self.features),
            )


if __name__ == "__main__":
    unittest.main()

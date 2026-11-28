import unittest

from sales_intelligence.conversion_prediction.output import (
    build_conversion_output,
)


class ConversionOutputTests(unittest.TestCase):

    def test_output_contains_ml_prediction_and_classification_fields(self):
        records = [{"lead_id": 101}, {"lead_id": 102}]
        probabilities = [0.812345, 0.234567]
        predictions = [1, 0]

        result = build_conversion_output(
            records, probabilities, predictions
        )

        self.assertEqual(len(result), 2)
        self.assertEqual(
            set(result[0].keys()),
            {
                "lead_id",
                "conversion_probability",
                "conversion_prediction",
                "conversion_class",
            },
        )
        self.assertEqual(result[0]["conversion_probability"], 0.8123)
        self.assertEqual(result[0]["conversion_class"], "High")
        self.assertEqual(result[1]["conversion_prediction"], 0)
        self.assertEqual(result[1]["conversion_class"], "Low")

    def test_conversion_class_boundaries(self):
        records = [{"lead_id": i} for i in range(1, 6)]
        probabilities = [0.70, 0.69, 0.40, 0.39, 0.50]
        predictions = [1, 1, 0, 0, 1]

        result = build_conversion_output(records, probabilities, predictions)

        self.assertEqual(
            [item["conversion_class"] for item in result],
            ["High", "Medium", "Medium", "Low", "Medium"],
        )

    def test_rejects_probability_length_mismatch(self):
        with self.assertRaises(ValueError):
            build_conversion_output(
                [{"lead_id": 1}], [], [1]
            )

    def test_rejects_prediction_length_mismatch(self):
        with self.assertRaises(ValueError):
            build_conversion_output(
                [{"lead_id": 1}], [0.5], []
            )


if __name__ == "__main__":
    unittest.main()

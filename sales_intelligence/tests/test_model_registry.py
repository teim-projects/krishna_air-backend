import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import joblib

from sales_intelligence.conversion_prediction import model_registry


class ProductionModelRegistryTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.model_path = Path(self.temp_dir.name) / "model.joblib"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_missing_artifact_returns_none(self):
        with patch.object(
            model_registry,
            "get_production_model_path",
            return_value=self.model_path,
        ):
            self.assertIsNone(
                model_registry.load_approved_production_model()
            )

    def test_valid_production_artifact_loads(self):
        artifact = {
            "model": "test-model",
            "model_type": "production",
            "approved": True,
            "metrics": {"accuracy": 0.9},
        }
        joblib.dump(artifact, self.model_path)

        with patch.object(
            model_registry,
            "get_production_model_path",
            return_value=self.model_path,
        ):
            result = model_registry.load_approved_production_model()

        self.assertEqual(result["model"], "test-model")
        self.assertEqual(result["model_type"], "production")

    def test_development_artifact_is_rejected(self):
        joblib.dump(
            {"model": "test-model", "model_type": "development"},
            self.model_path,
        )

        with patch.object(
            model_registry,
            "get_production_model_path",
            return_value=self.model_path,
        ):
            with self.assertRaises(ValueError):
                model_registry.load_approved_production_model()

    def test_artifact_without_model_is_rejected(self):
        joblib.dump(
            {"model_type": "production"},
            self.model_path,
        )

        with patch.object(
            model_registry,
            "get_production_model_path",
            return_value=self.model_path,
        ):
            with self.assertRaises(ValueError):
                model_registry.load_approved_production_model()


    def test_unapproved_production_artifact_is_rejected(self):
        joblib.dump(
            {
                "model": "test-model",
                "model_type": "production",
                "approved": False,
            },
            self.model_path,
        )

        with patch.object(
            model_registry,
            "get_production_model_path",
            return_value=self.model_path,
        ):
            with self.assertRaises(ValueError):
                model_registry.load_approved_production_model()
    def test_non_dictionary_artifact_is_rejected(self):
        joblib.dump(["invalid-artifact"], self.model_path)

        with patch.object(
            model_registry,
            "get_production_model_path",
            return_value=self.model_path,
        ):
            with self.assertRaises(ValueError):
                model_registry.load_approved_production_model()


if __name__ == "__main__":
    unittest.main()

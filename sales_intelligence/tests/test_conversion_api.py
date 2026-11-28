from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase


class LeadConversionAPITest(APITestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="conversion_test_user@example.com",
            password="test-password-123",
        )
        self.client.force_authenticate(user=self.user)

    @patch("sales_intelligence.views.get_krishna_lead_features")
    @patch("sales_intelligence.views.predict_conversion_pipeline")
    @patch("sales_intelligence.views.train_conversion_pipeline")
    def test_conversion_api_response(
        self,
        mock_train,
        mock_predict,
        mock_features,
    ):
        mock_train.return_value = object()

        mock_features.return_value = [
            {"lead_id": 101},
            {"lead_id": 102},
        ]

        mock_predict.return_value = [
            {
                "lead_id": 101,
                "conversion_probability": 0.75,
                "conversion_prediction": 1,
            },
            {
                "lead_id": 102,
                "conversion_probability": 0.25,
                "conversion_prediction": 0,
            },
        ]

        response = self.client.get(
            "/sales-intelligence/lead-conversion/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["model"], "Logistic Regression")
        self.assertEqual(response.data["model_type"], "development")
        self.assertFalse(response.data["production_ready"])
        self.assertIn("synthetic data", response.data["prediction_notice"])
        self.assertEqual(response.data["total_leads"], 2)

        self.assertEqual(
            set(response.data["predictions"][0].keys()),
            {
                "lead_id",
                "conversion_probability",
                "conversion_prediction",
            },
        )

        mock_train.assert_called_once()
        mock_predict.assert_called_once()

    def test_conversion_api_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(
            "/sales-intelligence/lead-conversion/"
        )

        self.assertIn(response.status_code, [401, 403])



    def test_approved_production_model_is_used_without_synthetic_training(self):
        production_model = object()

        artifact = {
            "model": production_model,
            "model_type": "production",
            "approved": True,
            "metrics": {"accuracy": 0.90},
        }

        expected_predictions = [
            {
                "lead_id": 101,
                "conversion_probability": 0.90,
                "conversion_prediction": 1,
            }
        ]

        with patch(
            "sales_intelligence.views.load_approved_production_model",
            return_value=artifact,
        ) as mock_loader, patch(
            "sales_intelligence.views.get_krishna_lead_features",
            return_value=[{"lead_id": 101}],
        ), patch(
            "sales_intelligence.views.predict_conversion_pipeline",
            return_value=expected_predictions,
        ) as mock_predict, patch(
            "sales_intelligence.views.train_conversion_pipeline",
        ) as mock_train:

            response = self.client.get(
                "/sales-intelligence/lead-conversion/"
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["model_type"], "production")
        self.assertTrue(response.data["production_ready"])
        self.assertEqual(
            response.data["production_metrics"],
            {"accuracy": 0.90},
        )
        self.assertIsNone(response.data["development_data"])
        self.assertEqual(
            response.data["predictions"],
            expected_predictions,
        )

        mock_loader.assert_called_once()
        mock_predict.assert_called_once_with(
            production_model,
            [{"lead_id": 101}],
        )
        mock_train.assert_not_called()

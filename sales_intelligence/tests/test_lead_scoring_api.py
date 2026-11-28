from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase


class LeadScoringAPITest(APITestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="scoring_test_user@example.com",
            password="test-password-123",
        )
        self.client.force_authenticate(user=self.user)

    @patch("sales_intelligence.views.create_scoring_report")
    @patch("sales_intelligence.views.score_leads")
    @patch("sales_intelligence.views.train_development_model")
    @patch("sales_intelligence.views.get_krishna_lead_features")
    def test_lead_scoring_api_response(
        self, mock_features, mock_train, mock_score, mock_report
    ):
        features = [
            {"lead_id": 101},
            {"lead_id": 102},
        ]
        scored = [
            {"lead_id": 101, "lead_score": 75.5},
            {"lead_id": 102, "lead_score": 32.0},
        ]
        report = {
            "total_leads": 2,
            "model": "Random Forest Classifier",
            "model_type": "development",
            "production_ready": False,
            "leads": scored,
        }

        mock_features.return_value = features
        mock_train.return_value = object()
        mock_score.return_value = scored
        mock_report.return_value = report

        response = self.client.get(
            "/sales-intelligence/lead-scoring/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, report)
        self.assertEqual(response.data["total_leads"], 2)
        self.assertFalse(response.data["production_ready"])
        mock_features.assert_called_once()
        mock_train.assert_called_once()
        mock_score.assert_called_once_with(features, mock_train.return_value)
        mock_report.assert_called_once_with(scored)

    def test_lead_scoring_api_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(
            "/sales-intelligence/lead-scoring/"
        )

        self.assertIn(response.status_code, [401, 403])

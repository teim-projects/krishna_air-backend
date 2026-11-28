from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase


class LeadRecommendationsAPITest(APITestCase):

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="recommendation_test_user@example.com",
            password="test-password-123",
        )
        self.client.force_authenticate(user=self.user)

    @patch("sales_intelligence.views.sync_recommendation_notifications")
    @patch("sales_intelligence.views.bucket_leads")
    @patch("sales_intelligence.views.recommend_leads")
    @patch("sales_intelligence.views.score_leads")
    @patch("sales_intelligence.views.train_development_model")
    @patch("sales_intelligence.views.get_krishna_lead_features")
    def test_recommendations_api_response(
        self,
        mock_features,
        mock_train,
        mock_score,
        mock_recommend,
        mock_bucket,
        mock_notifications,
    ):
        features = [
            {"lead_id": 101},
            {"lead_id": 102},
        ]
        scored = [
            {"lead_id": 101, "lead_score": 75.5},
            {"lead_id": 102, "lead_score": 32.0},
        ]
        recommendations = [
            {
                "lead_id": 101,
                "lead_score": 75.5,
                "bucket": "Quotation Follow-up",
                "reason": "A quotation is recorded for this lead.",
                "recommended_action": "Review the quotation status.",
            },
            {
                "lead_id": 102,
                "lead_score": 32.0,
                "bucket": "Needs Engagement",
                "reason": "No follow-up activity is recorded for this lead.",
                "recommended_action": "Confirm the customer's requirements.",
            },
        ]
        buckets = [
            {
                "bucket": "Quotation Follow-up",
                "count": 1,
                "leads": [recommendations[0]],
            },
            {
                "bucket": "Needs Engagement",
                "count": 1,
                "leads": [recommendations[1]],
            },
        ]

        mock_features.return_value = features
        mock_train.return_value = object()
        mock_score.return_value = scored
        mock_recommend.return_value = recommendations
        mock_bucket.return_value = buckets

        response = self.client.get(
            "/sales-intelligence/lead-recommendations/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["crm"], "Krishna CRM")
        self.assertEqual(response.data["total_leads"], 2)
        self.assertEqual(response.data["recommendations"], recommendations)
        self.assertEqual(response.data["buckets"], buckets)

        mock_features.assert_called_once()
        mock_train.assert_called_once()
        mock_score.assert_called_once_with(features, mock_train.return_value)
        mock_recommend.assert_called_once_with(scored)
        mock_bucket.assert_called_once_with(recommendations)
        mock_notifications.assert_called_once_with(recommendations)

    def test_recommendations_api_requires_authentication(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(
            "/sales-intelligence/lead-recommendations/"
        )

        self.assertIn(response.status_code, [401, 403])

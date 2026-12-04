
import numpy as np

from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from quotation.models import Quotation, QuotationVersion


def build_demo_model():
    """Synthetic demonstration model; not validated for business use."""
    rng = np.random.default_rng(42)
    count = 300

    amounts = rng.uniform(5000, 500000, count)
    versions = rng.integers(1, 6, count)
    days = rng.integers(0, 180, count)

    X = np.column_stack([amounts, versions, days])

    score = (
        1.0
        - amounts / 500000
        - versions * 0.25
        - days / 100
        + rng.normal(0, 0.5, count)
    )
    y = (score > -0.7).astype(int)

    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(random_state=42),
    )
    model.fit(X, y)
    return model


DEMO_MODEL = build_demo_model()


class QuoteConversionPredictionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """GET customers, or quotations for a selected customer."""

        customer_id = request.query_params.get("customer_id")

        if customer_id:
            quotations = (
                Quotation.objects
                .filter(customer_id=customer_id)
                .select_related("customer")
                .prefetch_related("versions")
                .order_by("-created_at")
            )

            results = []

            for quotation in quotations:
                version = (
                    quotation.versions.filter(is_active=True).first()
                    or quotation.versions.order_by("-created_at").first()
                )

                results.append({
                    "id": quotation.id,
                    "quotation_no": quotation.quotation_no,
                    "subject": quotation.subject,
                    "created_at": quotation.created_at.isoformat(),
                    "customer_id": quotation.customer_id,
                    "customer_name": quotation.customer.name,
                    "version_count": quotation.versions.count(),
                    "quote_amount": (
                        float(version.grand_total) if version else None
                    ),
                    "active_version_id": version.id if version else None,
                })

            return Response({"quotations": results})

        customers = (
            Quotation.objects
            .filter(customer__isnull=False)
            .values("customer_id", "customer__name")
            .distinct()
            .order_by("customer__name")
        )

        return Response({
            "customers": [
                {
                    "id": row["customer_id"],
                    "name": row["customer__name"],
                }
                for row in customers
            ]
        })

    def post(self, request):
        """Predict for a quotation selected from the CRM."""

        quotation_id = request.data.get("quotation_id")

        if not quotation_id:
            return Response(
                {"error": "quotation_id is required."},
                status=400,
            )

        try:
            quotation = (
                Quotation.objects
                .select_related("customer")
                .get(pk=quotation_id)
            )
        except (Quotation.DoesNotExist, ValueError, TypeError):
            return Response(
                {"error": "Quotation not found."},
                status=404,
            )

        version = (
            quotation.versions.filter(is_active=True).first()
            or quotation.versions.order_by("-created_at").first()
        )

        if version is None:
            return Response(
                {"error": "This quotation has no version to predict."},
                status=400,
            )

        amount = float(version.grand_total)
        version_count = quotation.versions.count()
        days = max(
            0,
            (timezone.now() - quotation.created_at).days,
        )

        features = np.array([[amount, version_count, days]])
        probability = float(DEMO_MODEL.predict_proba(features)[0][1])

        if probability >= 0.70:
            priority = "High"
        elif probability >= 0.40:
            priority = "Medium"
        else:
            priority = "Low"

        return Response({
            "customer": {
                "id": quotation.customer_id,
                "name": quotation.customer.name,
            },
            "quotation": {
                "id": quotation.id,
                "quotation_no": quotation.quotation_no,
                "subject": quotation.subject,
            },
            "model": "Logistic Regression",
            "mode": "SYNTHETIC_DEMO_ONLY",
            "quote_conversion_probability": round(probability, 4),
            "priority": priority,
            "features": {
                "quote_amount": amount,
                "version_count": version_count,
                "days_since_quote": days,
            },
        })

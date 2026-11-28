from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .crm_adapters.krishna.lead import get_krishna_lead_features
from .lead_scoring.scoring_engine import score_leads
from .lead_scoring.scoring_report import create_scoring_report
from .development_data.synthetic.model_training import train_development_model
from .conversion_prediction.pipeline import (
    train_conversion_pipeline,
    predict_conversion_pipeline,
)
from .conversion_prediction.model_registry import load_approved_production_model
from .development_data.synthetic.lead_conversion_training_data import (
    SYNTHETIC_LEAD_CONVERSION_DATA,
)
from .recommendation_engine.engine import recommend_leads, bucket_leads


class LeadScoringView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        features = get_krishna_lead_features()
        model = train_development_model()
        scored_leads = score_leads(features, model)
        return Response(create_scoring_report(scored_leads))


class LeadConversionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        production_artifact = load_approved_production_model()

        if production_artifact is not None:
            model = production_artifact["model"]
            model_type = "production"
            production_ready = True
            prediction_notice = (
                "Predictions generated using the approved "
                "production Logistic Regression model."
            )
            development_data = None
            production_metrics = production_artifact.get("metrics", {})
        else:
            training_records = SYNTHETIC_LEAD_CONVERSION_DATA
            training_features = []
            training_outcomes = []

            for record in training_records:
                features = {
                    key: value
                    for key, value in record.items()
                    if key != "converted"
                }
                training_features.append(features)
                training_outcomes.append({"converted": record["converted"]})

            model = train_conversion_pipeline(
                training_features,
                training_outcomes,
            )
            model_type = "development"
            production_ready = False
            prediction_notice = (
                "Experimental predictions trained on synthetic data. "
                "Not validated for production use."
            )
            development_data = {
                "records": len(training_records),
                "description": (
                    "Synthetic development data based on "
                    "Krishna CRM feature patterns."
                ),
            }
            production_metrics = None

        krishna_features = get_krishna_lead_features()
        predictions = predict_conversion_pipeline(model, krishna_features)

        return Response({
            "model": "Logistic Regression",
            "model_type": model_type,
            "production_ready": production_ready,
            "prediction_notice": prediction_notice,
            "development_data": development_data,
            "production_metrics": production_metrics,
            "crm": "Krishna CRM",
            "total_leads": len(predictions),
            "predictions": predictions,
        })


class LeadRecommendationsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        features = get_krishna_lead_features()
        model = train_development_model()
        scored_leads = score_leads(features, model)
        recommendations = recommend_leads(scored_leads)
        buckets = bucket_leads(recommendations)

        return Response({
            "crm": "Krishna CRM",
            "total_leads": len(recommendations),
            "buckets": buckets,
            "recommendations": recommendations,
        })

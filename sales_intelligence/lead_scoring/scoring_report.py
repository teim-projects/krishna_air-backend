"""Report containing ML-generated lead scores."""


def create_scoring_report(scored_leads):
    high = sum(1 for lead in scored_leads if lead.get("priority") == "High")
    medium = sum(1 for lead in scored_leads if lead.get("priority") == "Medium")
    low = sum(1 for lead in scored_leads if lead.get("priority") == "Low")

    return {
        "total_leads": len(scored_leads),
        "high": high,
        "medium": medium,
        "low": low,
        "model": "Random Forest Classifier",
        "model_type": "development",
        "production_ready": False,
        "scoring_notice": (
            "Experimental ML scores trained on synthetic data. "
            "Not validated for production use."
        ),
        "leads": [
            {
                "lead_id": lead.get("lead_id"),
                "customer": lead.get("customer"),
                "lead_score": lead.get("lead_score"),
                "priority": lead.get("priority"),
            }
            for lead in scored_leads
        ],
    }

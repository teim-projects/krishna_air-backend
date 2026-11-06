
"""
Explain existing lead scores without changing the scoring engine.
"""

from sales_intelligence.lead_scoring.scoring_rules import (
    get_source_score,
    get_stage_score,
    get_followup_score,
    get_engagement_score,
    get_quotation_score,
    get_quote_value_score,
    get_recency_score,
)


def explain_lead_score(lead):
    """Reproduce the existing scoring components for explanation."""

    factors = [
        {
            "key": "source_quality",
            "label": "Source quality",
            "points": get_source_score(
                lead.get("source_quality")
            ),
            "max_points": 15,
            "suggestion": "Review lead source quality and focus on promising sources.",
        },
        {
            "key": "stage_strength",
            "label": "Sales stage strength",
            "points": get_stage_score(
                lead.get("stage_strength")
            ),
            "max_points": 20,
            "suggestion": "Confirm requirements and update the lead's sales stage when appropriate.",
        },
        {
            "key": "followup_count",
            "label": "Follow-up activity",
            "points": get_followup_score(
                lead.get("followup_count", 0)
            ),
            "max_points": 15,
            "suggestion": "Record meaningful follow-ups and agree on the next contact date.",
        },
        {
            "key": "engagement_level",
            "label": "Customer engagement",
            "points": get_engagement_score(
                lead.get("engagement_level")
            ),
            "max_points": 15,
            "suggestion": "Ask about the customer's AC requirements, concerns, and purchase timeline.",
        },
        {
            "key": "has_quotation",
            "label": "Quotation availability",
            "points": get_quotation_score(
                lead.get("has_quotation", False)
            ),
            "max_points": 10,
            "suggestion": "Prepare a suitable quotation if the requirements are sufficiently clear.",
        },
        {
            "key": "quote_value",
            "label": "Quotation value",
            "points": get_quote_value_score(
                lead.get("quote_value", 0)
            ),
            "max_points": 15,
            "suggestion": "Check the quoted solution and value against the customer's actual needs.",
        },
        {
            "key": "activity_age_days",
            "label": "Activity recency",
            "points": get_recency_score(
                lead.get("activity_age_days")
            ),
            "max_points": 10,
            "suggestion": "Reconnect with the customer if follow-up is due.",
        },
    ]

    total = sum(item["points"] for item in factors)

    for item in factors:
        item["reason"] = (
            f'{item["points"]} of {item["max_points"]} points earned.'
        )

    improvement_areas = [
        item for item in factors
        if item["points"] < item["max_points"]
    ]

    improvement_areas.sort(
        key=lambda item: (
            item["max_points"] - item["points"]
        ),
        reverse=True,
    )

    return {
        "calculated_score": total,
        "factors": factors,
        "improvement_areas": improvement_areas,
        "score_matches_existing": (
            total == lead.get("lead_score")
            if lead.get("lead_score") is not None
            else None
        ),
    }

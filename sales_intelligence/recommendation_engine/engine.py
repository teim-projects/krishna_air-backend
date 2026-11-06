
"""
Lead recommendation engine.

This module adds recommendations without changing
the existing scoring rules or database schema.
"""

from .score_explanation import explain_lead_score


def get_next_priority_target(score):
    """Return the next priority threshold and points needed."""

    if score < 50:
        return {
            "next_priority": "Medium",
            "target_score": 50,
            "points_needed": 50 - score,
        }

    if score < 80:
        return {
            "next_priority": "High",
            "target_score": 80,
            "points_needed": 80 - score,
        }

    return {
        "next_priority": None,
        "target_score": None,
        "points_needed": 0,
    }



def get_lead_recommendation(lead):
    """Generate a recommendation for one already-scored lead."""

    score = lead.get("lead_score", 0)
    priority = lead.get("priority", "Low")
    followups = lead.get("followup_count") or 0
    activity_age = lead.get("activity_age_days")
    has_quotation = bool(lead.get("has_quotation", False))

    explanation = explain_lead_score(lead)

    # Prioritize existing quotations and high-intent opportunities first.
    if priority == "High" and has_quotation:
        bucket = "Close-ready"
        action = (
            "Check whether the customer has reviewed the quotation, "
            "resolve outstanding concerns, and agree on the next step."
        )

    elif has_quotation:
        bucket = "Quotation Follow-up"
        action = (
            "Review the quotation status, check the customer's recorded "
            "response, address outstanding questions, and agree on the "
            "next step."
        )

    # Next, identify leads that need contact or re-engagement.
    elif followups == 0:
        bucket = "Needs Engagement"
        action = (
            "Review the customer's recorded details, contact them where "
            "appropriate, confirm their AC requirements and budget, "
            "and record the outcome and next follow-up."
        )

    elif activity_age is None or activity_age > 7:
        bucket = "Follow-up Overdue"
        action = (
            "Review the last recorded interaction, reconnect with the "
            "customer where appropriate, confirm any changes in "
            "requirements, and record the next follow-up."
        )

    # Then identify qualification and sales-progress needs.
    elif priority == "Low":
        bucket = "Needs Qualification"
        action = (
            "Review the available lead information and identify missing "
            "qualification details, such as AC requirements, budget, "
            "decision-maker, or purchase timeline."
        )

    else:
        bucket = "Needs Sales Progress"
        action = (
            "Review the current sales stage, clarify outstanding "
            "requirements, and record the next appropriate sales step."
        )

    target = get_next_priority_target(score)

    improvement_actions = []

    for factor in explanation["improvement_areas"][:3]:
        improvement_actions.append({
            "factor": factor["label"],
            "points_available": (
                factor["max_points"] - factor["points"]
            ),
            "suggestion": factor["suggestion"],
        })

    return {
        "lead_id": lead.get("lead_id"),
        "customer": lead.get("customer"),
        "lead_score": score,
        "priority": priority,
        "bucket": bucket,
        "reason": (
            f"This lead scored {score}/100 and is classified "
            f"as {priority} priority under the current scoring rules."
        ),
        "score_explanation": explanation,
        "next_priority_target": target,
        "recommended_action": action,
        "improvement_actions": improvement_actions,
    }



def recommend_leads(scored_leads):
    """Return recommendation details for every scored lead."""

    return [
        get_lead_recommendation(lead)
        for lead in scored_leads
    ]


def bucket_leads(recommendations):
    """Group recommendations by their actionable bucket."""

    buckets = {}

    for recommendation in recommendations:
        bucket_name = recommendation["bucket"]

        if bucket_name not in buckets:
            buckets[bucket_name] = {
                "bucket": bucket_name,
                "count": 0,
                "leads": [],
            }

        buckets[bucket_name]["count"] += 1
        buckets[bucket_name]["leads"].append(recommendation)

    return list(buckets.values())


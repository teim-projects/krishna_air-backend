"""CRM-independent recommendations based on recorded sales activity."""


def get_lead_recommendation(lead):
    """Recommend a next action using ML priority and CRM activity."""

    score = lead.get("lead_score")
    priority = lead.get("priority")
    followups = lead.get("followup_count") or 0
    activity_age = lead.get("activity_age_days")
    has_quotation = bool(lead.get("has_quotation", False))

    if priority == "High" and has_quotation:
        bucket = "Close-ready"
        reason = "High-priority lead with a recorded quotation."
        action = (
            "Review the quotation, resolve outstanding concerns, "
            "and agree on closure."
        )
    elif has_quotation:
        bucket = "Quotation Follow-up"
        reason = "A quotation is recorded for this lead."
        action = "Review quotation status and follow up with the customer."
    elif followups == 0:
        bucket = "Needs Engagement"
        reason = "No follow-up activity is recorded."
        action = "Contact the customer and record the outcome."
    elif activity_age is None or activity_age > 7:
        bucket = "Follow-up Overdue"
        reason = (
            "The last recorded activity is missing or more than "
            "seven days old."
        )
        action = "Reconnect with the customer and record the next follow-up."
    elif priority == "Low":
        bucket = "Needs Qualification"
        reason = "The lead has low ML priority."
        action = (
            "Review missing qualification details and confirm requirements."
        )
    else:
        bucket = "Needs Sales Progress"
        reason = "The lead needs its next sales step."
        action = (
            "Review the sales stage and record the next appropriate action."
        )

    return {
        "lead_id": lead.get("lead_id"),
        "customer": lead.get("customer"),
        "lead_score": score,
        "priority": priority,
        "bucket": bucket,
        "reason": reason,
        "recommended_action": action,
    }



def recommend_leads(scored_leads):
    return [get_lead_recommendation(lead) for lead in scored_leads]


def bucket_leads(recommendations):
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

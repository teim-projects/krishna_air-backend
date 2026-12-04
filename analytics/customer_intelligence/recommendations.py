
from django.utils import timezone


def build_customer_recommendation(
    leads,
    transaction_count=0,
):
    """
    Generate a transparent CRM action recommendation.
    This does not infer customer satisfaction or sentiment.
    """
    today = timezone.localdate()

    active_leads = [
        lead for lead in leads
        if lead.get("status") in ("open", "in_process")
    ]

    overdue_leads = [
        lead for lead in active_leads
        if lead.get("followup_date")
        and lead["followup_date"] < today
    ]

    if overdue_leads:
        lead = min(
            overdue_leads,
            key=lambda item: item["followup_date"],
        )
        return {
            "recommended_action": "Verify overdue lead status",
            "recommendation_reason": (
                f"Lead #{lead['id']} is still marked "
                f"{lead['status']} with a follow-up date of "
                f"{lead['followup_date']}. Confirm whether "
                "contact is still required and update the lead record."
            ),
            "priority": "High",
        }
    
    if active_leads:
        lead = active_leads[0]
        remarks = (lead.get("remarks") or "").lower()

        if any(word in remarks for word in ("quotation", "qtn", "quote")):
            action = "Follow up on quotation"
            reason = (
                f"Open lead #{lead['id']} contains a "
                "quotation-related note."
            )
        else:
            action = "Confirm next steps with customer"
            reason = (
                f"Lead #{lead['id']} is currently "
                f"{lead['status']}."
            )

        return {
            "recommended_action": action,
            "recommendation_reason": reason,
            "priority": "Medium",
        }

    if transaction_count > 0:
        return {
            "recommended_action": "Review future service opportunity",
            "recommendation_reason": (
                "The customer has invoice history and no currently "
                "open or in-process leads."
            ),
            "priority": "Medium",
        }

    if leads:
        return {
            "recommended_action": "Review completed lead history",
            "recommendation_reason": (
                "No open or in-process leads were found. "
                "Review the recorded history before contacting the customer."
            ),
            "priority": "Low",
        }

    return {
        "recommended_action": "Assess customer requirements",
        "recommendation_reason": (
            "No lead history or invoice transactions were found."
        ),
        "priority": "Low",
    }

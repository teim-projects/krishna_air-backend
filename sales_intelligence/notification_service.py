from collections import defaultdict

from django.db import transaction
from django.db.models import Q

from api.models import CustomUser, Notification
from lead_management.models import lead_management


NOTIFICATION_TAG = "SALES_INTELLIGENCE"
GROUP_REFERENCE_TYPE = "sales_intelligence_group"


def get_notification_recipients(lead, admin_recipients=None):
    """
    Return all users who should receive notifications for this lead:
    - Admins, sub-admins, and superusers receive notifications for ALL leads.
    - Assigned salesperson receives notifications for their assigned leads.
    """
    if admin_recipients is None:
        admin_recipients = list(
            CustomUser.objects.filter(
                Q(is_superuser=True)
                | Q(role__name__iexact="admin")
                | Q(role__name__iexact="sub-admin"),
                is_active=True,
            ).distinct()
        )

    recipients_dict = {user.id: user for user in admin_recipients}

    if lead.assign_to_id:
        if getattr(lead, "assign_to", None) and lead.assign_to.is_active:
            recipients_dict[lead.assign_to.id] = lead.assign_to
        else:
            assigned_user = CustomUser.objects.filter(
                pk=lead.assign_to_id,
                is_active=True,
            ).first()
            if assigned_user:
                recipients_dict[assigned_user.id] = assigned_user

    return list(recipients_dict.values())


def sync_recommendation_notifications(recommendations):
    """
    Create one Sales Intelligence notification per recipient and bucket.
    Include every recommended lead visible to that recipient.
    """
    recommendations = list(recommendations)

    lead_ids = {
        item.get("lead_id")
        for item in recommendations
        if item.get("lead_id") is not None
    }

    leads_by_id = {
        lead.id: lead
        for lead in lead_management.objects.select_related(
            "assign_to"
        ).filter(id__in=lead_ids)
    }

    admin_recipients = list(
        CustomUser.objects.filter(
            Q(is_superuser=True)
            | Q(role__name__iexact="admin")
            | Q(role__name__iexact="sub-admin"),
            is_active=True,
        ).distinct()
    )

    # Group recommended leads by recipient and recommendation bucket.
    groups = defaultdict(list)
    recipient_map = {}

    for item in recommendations:
        lead = leads_by_id.get(item.get("lead_id"))
        if lead is None:
            continue

        bucket = item.get("bucket") or "Other Recommendations"
        customer = item.get("customer") or f"Lead #{lead.id}"

        lead_entry = {
            "lead_id": lead.id,
            "customer": customer,
            "priority": item.get("priority", ""),
            "recommended_action": item.get("recommended_action", ""),
        }

        for recipient in get_notification_recipients(lead, admin_recipients=admin_recipients):
            recipient_map[recipient.id] = recipient
            groups[(recipient.id, bucket)].append(lead_entry)

    created_count = 0

    with transaction.atomic():
        for (recipient_id, bucket), entries in groups.items():
            recipient = recipient_map.get(recipient_id) or CustomUser.objects.get(pk=recipient_id)

            # Stable order and deduplication makes descriptions consistent across refreshes.
            unique_entries = {entry["lead_id"]: entry for entry in entries}
            entries = sorted(unique_entries.values(), key=lambda entry: entry["lead_id"])

            title = f"⚠️ {bucket}"

            lines = [
                f"{len(entries)} leads need attention.",
                "",
                "Customers:",
            ]

            # List each customer on a separate line.
            for entry in entries:
                lines.append(
                    f"- {entry['customer']} (Lead #{entry['lead_id']})"
                )

            # Show each unique recommended action only once.
            actions = list(dict.fromkeys(
                entry["recommended_action"].strip()
                for entry in entries
                if entry["recommended_action"].strip()
            ))

            if len(actions) == 1:
                lines.extend([
                    "",
                    "Recommended action:",
                    actions[0],
                ])
            elif len(actions) > 1:
                lines.extend(["", "Recommended actions:"])
                for action in actions:
                    lines.append(f"- {action}")

            description = "\n".join(lines)

            previous = Notification.objects.filter(
                recipient=recipient,
                notification_type="LEAD",
                tag=NOTIFICATION_TAG,
                reference_type=GROUP_REFERENCE_TYPE,
                title=title,
            ).order_by("-created_at", "-id").first()

            if previous:
                if previous.description != description:
                    previous.description = description
                    previous.is_read = False
                    previous.save(
                        update_fields=["description", "is_read"]
                    )
                continue

            Notification.objects.create(
                recipient=recipient,
                notification_type="LEAD",
                tag=NOTIFICATION_TAG,
                title=title,
                description=description,
                reference_type=GROUP_REFERENCE_TYPE,
                reference_id=None,
                is_read=False,
            )

            created_count += 1

        # Remove old per-lead Sales Intelligence notifications after
        # the group notifications have been created or updated.
        Notification.objects.filter(
            tag=NOTIFICATION_TAG,
            reference_type="lead",
        ).delete()

    return created_count
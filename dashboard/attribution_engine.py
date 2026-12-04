
from collections import defaultdict
from datetime import datetime

MARKETING_CHANNELS = {
    # Existing CRM channels
    "google_ads",
    "indiamart",
    "justdial",
    "bni",
    "reference",
    "existing_customer",
    "scgt",
    "architect/interior_designer",
    "other",

    # Kaggle dataset channels
    "email",
    "search ads",
    "social media",
    "display ads",
    "referral",
    "direct traffic",
    "retargeting",
}


def normalize_channel(value):
    return str(value).strip().lower()


def normalize_event(item):
    """Map Kaggle or CRM field names into a common format."""
    customer_id = item.get("customer_id", item.get("User ID"))
    touchpoint_date = item.get(
        "touchpoint_date", item.get("Timestamp")
    )
    channel = item.get("channel", item.get("Channel"))
    converted = item.get("converted", item.get("Conversion"))

    if customer_id is None or touchpoint_date is None:
        raise ValueError(
            "Each touchpoint must contain a customer ID and timestamp."
        )

    if channel is None or str(channel).strip() == "":
        raise ValueError("Each touchpoint must contain a channel.")

    if isinstance(touchpoint_date, datetime):
        parsed_date = touchpoint_date
    else:
        parsed_date = datetime.fromisoformat(str(touchpoint_date))

    return {
        **item,
        "customer_id": str(customer_id),
        "touchpoint_date": parsed_date.isoformat(),
        "channel": str(channel).strip(),
        "converted": str(converted).strip().lower()
        in {"true", "1", "yes"},
    }


def calculate_attribution(touchpoints):
    grouped = defaultdict(list)

    for raw_item in touchpoints:
        item = normalize_event(raw_item)
        grouped[item["customer_id"]].append(item)

    credit = {
        "first_touch": defaultdict(float),
        "last_touch": defaultdict(float),
        "linear": defaultdict(float),
    }

    journeys = []
    converted_customers = 0

    for customer_id, events in grouped.items():
        events = sorted(
            events,
            key=lambda event: datetime.fromisoformat(
                event["touchpoint_date"]
            ),
        )

        journey = {
            "customer_id": customer_id,
            "touchpoints": events,
            "converted": any(
                event["converted"] for event in events
            ),
        }
        journeys.append(journey)

        if not journey["converted"]:
            continue

        eligible = [
            event for event in events
            if normalize_channel(event["channel"])
            in MARKETING_CHANNELS
        ]

        if not eligible:
            continue

        converted_customers += 1

        first_channel = normalize_channel(eligible[0]["channel"])
        last_channel = normalize_channel(eligible[-1]["channel"])

        credit["first_touch"][first_channel] += 1.0
        credit["last_touch"][last_channel] += 1.0

        share = 1.0 / len(eligible)

        for event in eligible:
            channel = normalize_channel(event["channel"])
            credit["linear"][channel] += share

    channels = sorted({
        channel
        for model in credit.values()
        for channel in model
    })

    summary = [
        {
            "channel": channel,
            "first_touch": round(credit["first_touch"][channel], 4),
            "last_touch": round(credit["last_touch"][channel], 4),
            "linear": round(credit["linear"][channel], 4),
        }
        for channel in channels
    ]

    totals = {
        model: round(sum(values.values()), 4)
        for model, values in credit.items()
    }

    insights = []

    for model_name, label in [
        ("first_touch", "first-touch"),
        ("last_touch", "last-touch"),
        ("linear", "linear"),
    ]:
        if credit[model_name]:
            winner = max(
                credit[model_name],
                key=credit[model_name].get,
            )
            insights.append({
                "model": model_name,
                "message": (
                    f"{winner} receives the highest credited "
                    f"conversion contribution under {label} attribution."
                ),
                "credit": round(credit[model_name][winner], 4),
            })

    return {
        "journeys": journeys,
        "channel_summary": summary,
        "model_totals": totals,
        "converted_customers_attributed": converted_customers,
        "insights": insights,
        "data_status": "KAGGLE_DATASET",
    }

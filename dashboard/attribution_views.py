
import csv
from pathlib import Path

from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .attribution_engine import calculate_attribution


DATA_FILE = (
    Path(__file__).resolve().parent
    / "data"
    / "synthetic_touchpoints.csv"
)


@require_GET
def campaign_attribution_demo(request):
    if not DATA_FILE.exists():
        return JsonResponse(
            {"error": "Attribution dataset not found."},
            status=500,
        )

    try:
        with DATA_FILE.open(
            mode="r", newline="", encoding="utf-8-sig"
        ) as file:
            touchpoints = list(csv.DictReader(file))

        if not touchpoints:
            return JsonResponse(
                {"error": "Attribution dataset is empty."},
                status=400,
            )

        # Accept either Kaggle column names or legacy CRM names.
        columns = set(touchpoints[0].keys())

        kaggle_columns = {
            "User ID", "Timestamp", "Channel", "Conversion"
        }
        crm_columns = {
            "customer_id", "touchpoint_date", "channel", "converted"
        }

        if not (
            kaggle_columns.issubset(columns)
            or crm_columns.issubset(columns)
        ):
            return JsonResponse(
                {
                    "error": "Dataset columns do not match the "
                    "supported Kaggle or CRM format.",
                    "found_columns": sorted(columns),
                },
                status=400,
            )

        result = calculate_attribution(touchpoints)

    except (OSError, csv.Error, KeyError, ValueError, TypeError) as error:
        return JsonResponse(
            {"error": f"Could not calculate attribution: {error}"},
            status=400,
        )

    result["dataset_type"] = "kaggle"
    result["notice"] = (
        "Results are calculated from the imported Kaggle dataset. "
        "Attribution is rule-based and should not be interpreted "
        "as proof of causal marketing impact or actual company performance."
    )

    return JsonResponse(result)

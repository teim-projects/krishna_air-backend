from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from invoice.models import Invoice
from lead_management.models import Customer

from .models import CustomerIntelligenceSettings
from .churn_prediction import predict_churn, get_model_status


DOCUMENT_TYPE = "Customer Intelligence"


def get_customer_churn_prediction(
    customer, invoice_count, total_revenue,
    average_order_value, days_since_purchase,
):
    """Build CRM activity features and request an ML prediction."""
    amcs = customer.amc_contracts.all()
    services = customer.service_management_records.all()
    leads = customer.leads.all()
    quotations = customer.quotations.all()

    features = {
        "invoice_count": invoice_count,
        "total_revenue": float(total_revenue),
        "average_invoice_value": float(average_order_value),
        "days_since_last_invoice": (
            days_since_purchase if days_since_purchase is not None else -1
        ),
        "has_invoice": int(invoice_count > 0),
        "amc_count": amcs.count(),
        "active_amc_count": amcs.filter(status__iexact="ACTIVE").count(),
        "service_record_count": services.count(),
        "active_service_count": services.filter(
            contract_status__iexact="active"
        ).count(),
        "lead_count": leads.count(),
        "open_lead_count": leads.filter(status__iexact="open").count(),
        "in_process_lead_count": leads.filter(
            status__iexact="in_process"
        ).count(),
        "closed_lead_count": leads.filter(status__iexact="closed").count(),
        "quotation_count": quotations.count(),
    }
    return predict_churn(features)


def get_customer_metrics(customer, settings):
    """Calculate customer metrics from actual CRM records."""
    invoices = list(customer.invoices.all().order_by("invoice_date"))
    invoice_count = len(invoices)

    total_revenue = sum(
        (invoice.taxable_value or Decimal("0") for invoice in invoices),
        Decimal("0"),
    )
    average_order_value = (
        total_revenue / Decimal(invoice_count) if invoice_count else Decimal("0")
    )

    first_invoice = invoices[0].invoice_date if invoices else None
    last_invoice = invoices[-1].invoice_date if invoices else None
    today = timezone.localdate()

    # Purchase interval is descriptive only; it no longer determines churn.
    purchase_intervals = []
    invoice_dates = [invoice.invoice_date for invoice in invoices if invoice.invoice_date]
    for index in range(1, len(invoice_dates)):
        gap = (invoice_dates[index] - invoice_dates[index - 1]).days
        if gap > 0:
            purchase_intervals.append(gap)

    annual_frequency = None
    if invoice_count >= 2 and first_invoice:
        tenure_days = max((today - first_invoice).days, 365)
        annual_frequency = (
            Decimal(invoice_count) * Decimal("365") / Decimal(tenure_days)
        )

    expected_purchase_interval = None
    if invoice_count >= 2 and purchase_intervals:
        sorted_intervals = sorted(purchase_intervals)
        middle = len(sorted_intervals) // 2
        if len(sorted_intervals) % 2:
            expected_purchase_interval = Decimal(sorted_intervals[middle])
        else:
            expected_purchase_interval = (
                Decimal(sorted_intervals[middle - 1])
                + Decimal(sorted_intervals[middle])
            ) / Decimal("2")

    # CLV calculation preserved.
    clv = None
    if (
        annual_frequency is not None
        and settings.gross_margin_percentage is not None
        and settings.expected_relationship_duration is not None
    ):
        clv = (
            average_order_value
            * annual_frequency
            * settings.expected_relationship_duration
            * settings.gross_margin_percentage
            / Decimal("100")
        )

    # Revenue trend calculation preserved.
    revenue_trend = "Insufficient History"
    if invoice_count >= 4:
        invoice_revenues = [
            invoice.taxable_value or Decimal("0") for invoice in invoices
        ]
        midpoint = len(invoice_revenues) // 2
        previous_revenue = (
            sum(invoice_revenues[:midpoint], Decimal("0")) / Decimal(midpoint)
        )
        recent_revenue = (
            sum(invoice_revenues[midpoint:], Decimal("0"))
            / Decimal(len(invoice_revenues) - midpoint)
        )
        if recent_revenue > previous_revenue * Decimal("1.05"):
            revenue_trend = "Increasing"
        elif recent_revenue < previous_revenue * Decimal("0.95"):
            revenue_trend = "Decreasing"
        else:
            revenue_trend = "Stable"

    days_since_purchase = (
        max((today - last_invoice).days, 0) if last_invoice else None
    )

    # ML churn prediction only. No rule-based fallback.
    churn_prediction = get_customer_churn_prediction(
        customer=customer,
        invoice_count=invoice_count,
        total_revenue=total_revenue,
        average_order_value=average_order_value,
        days_since_purchase=days_since_purchase,
    )

    if invoice_count == 0:
        segment = "No purchase"
    elif invoice_count == 1:
        segment = "One-time customer"
    else:
        segment = "Repeat customer"

    return {
        "customer_id": customer.id,
        "customer_name": customer.name,
        "email": customer.email,
        "contact_number": customer.contact_number,
        "city": customer.city,
        "state": customer.state,
        "invoice_count": invoice_count,
        "total_revenue": total_revenue,
        "average_order_value": average_order_value,
        "first_invoice_date": first_invoice,
        "last_invoice_date": last_invoice,
        "days_since_purchase": days_since_purchase,
        "annual_purchase_frequency": annual_frequency,
        "expected_purchase_interval_days": expected_purchase_interval,
        "expected_relationship_duration": settings.expected_relationship_duration,
        "gross_margin_percentage": settings.gross_margin_percentage,
        "customer_lifetime_value": clv,
        "revenue_trend": revenue_trend,
        "churn_risk": churn_prediction["churn_risk"],
        "churn_probability": churn_prediction["churn_probability"],
        "churn_reason": churn_prediction["message"],
        "churn_reason_codes": churn_prediction["reason_codes"],
        "churn_model_status": churn_prediction["status"],
        "customer_value_band": "Not Calculated",
        "segment": segment,
    }


def assign_customer_value_bands(metrics):
    """Assign relative CLV bands; preserve existing ranking behaviour."""
    for item in metrics:
        item["customer_value_band"] = "Not Calculated"

    eligible = [
        item for item in metrics
        if item["customer_lifetime_value"] is not None
    ]
    if not eligible:
        return metrics

    ranked = sorted(
        eligible,
        key=lambda item: item["customer_lifetime_value"],
        reverse=True,
    )
    total = len(ranked)
    if total == 1:
        ranked[0]["customer_value_band"] = "Medium Value"
        return metrics

    high_count = max(1, int(total * 0.25))
    low_count = max(1, int(total * 0.25))
    for index, item in enumerate(ranked):
        if index < high_count:
            item["customer_value_band"] = "High Value"
        elif index >= total - low_count:
            item["customer_value_band"] = "Low Value"
        else:
            item["customer_value_band"] = "Medium Value"
    return metrics


def get_monthly_revenue():
    """Return actual invoice revenue for the latest 12 months."""
    today = timezone.localdate()
    start_month = today.replace(day=1)
    for _ in range(11):
        start_month = (start_month - timedelta(days=1)).replace(day=1)

    monthly_data = (
        Invoice.objects.filter(
            invoice_date__gte=start_month,
            invoice_date__lte=today,
        )
        .annotate(month=TruncMonth("invoice_date"))
        .values("month")
        .annotate(revenue=Sum("taxable_value"), invoice_count=Count("id"))
        .order_by("month")
    )
    revenue_lookup = {
        item["month"].strftime("%Y-%m"): item for item in monthly_data
    }

    results = []
    current_month = start_month
    for _ in range(12):
        key = current_month.strftime("%Y-%m")
        data = revenue_lookup.get(key, {})
        results.append({
            "month": current_month.strftime("%b %Y"),
            "revenue": data.get("revenue") or Decimal("0"),
            "invoice_count": data.get("invoice_count", 0),
        })
        next_month = current_month.replace(day=28) + timedelta(days=4)
        current_month = next_month.replace(day=1)
    return results


class CustomerIntelligenceOverviewView(APIView):
    document_type = DOCUMENT_TYPE
    permission_classes = [IsAuthenticated]

    def get(self, request):
        settings = CustomerIntelligenceSettings.get_settings()
        customers = Customer.objects.prefetch_related(
            "invoices",
            "amc_contracts",
            "service_management_records",
            "leads",
            "quotations",
        ).all()

        metrics = [
            get_customer_metrics(customer, settings) for customer in customers
        ]
        metrics = assign_customer_value_bands(metrics)

        total_revenue = sum(
            (item["total_revenue"] for item in metrics), Decimal("0")
        )
        total_invoices = sum(item["invoice_count"] for item in metrics)

        segment_counts = {
            "No purchase": 0,
            "One-time customer": 0,
            "Repeat customer": 0,
        }
        churn_counts = {
            "Low": 0,
            "Medium": 0,
            "High": 0,
            "Model Not Ready": 0,
        }
        value_band_counts = {
            "High Value": 0,
            "Medium Value": 0,
            "Low Value": 0,
            "Not Calculated": 0,
        }

        for item in metrics:
            segment_counts[item["segment"]] += 1
            risk = item["churn_risk"]
            if risk in churn_counts:
                churn_counts[risk] += 1
            else:
                churn_counts["Model Not Ready"] += 1
            value_band_counts[item["customer_value_band"]] += 1

        return Response({
            "total_customers": len(metrics),
            "customers_with_invoices": sum(
                1 for item in metrics if item["invoice_count"] > 0
            ),
            "total_invoices": total_invoices,
            "total_revenue": total_revenue,
            "average_invoice_value": (
                total_revenue / Decimal(total_invoices)
                if total_invoices else Decimal("0")
            ),
            "segments": segment_counts,
            "churn_risk": churn_counts,
            "churn_model": get_model_status(),
            "value_bands": value_band_counts,
            "monthly_revenue": get_monthly_revenue(),
            "configuration": {
                "gross_margin_percentage": settings.gross_margin_percentage,
                "expected_relationship_duration": (
                    settings.expected_relationship_duration
                ),
            },
        })


class CustomerIntelligenceCustomersView(APIView):
    document_type = DOCUMENT_TYPE
    permission_classes = [IsAuthenticated]

    def get(self, request):
        settings = CustomerIntelligenceSettings.get_settings()
        customers = Customer.objects.prefetch_related(
            "invoices",
            "amc_contracts",
            "service_management_records",
            "leads",
            "quotations",
        ).all()

        metrics = [
            get_customer_metrics(customer, settings) for customer in customers
        ]
        metrics = assign_customer_value_bands(metrics)

        segment = request.query_params.get("segment")
        churn_risk = request.query_params.get("churn_risk")
        search = request.query_params.get("search", "").strip().lower()
        value_band = request.query_params.get("value_band")

        if segment:
            metrics = [
                item for item in metrics
                if item["segment"].lower() == segment.lower()
            ]
        if churn_risk:
            metrics = [
                item for item in metrics
                if item["churn_risk"].lower() == churn_risk.lower()
            ]
        if value_band:
            metrics = [
                item for item in metrics
                if item["customer_value_band"].lower() == value_band.lower()
            ]
        if search:
            metrics = [
                item for item in metrics
                if search in (item["customer_name"] or "").lower()
                or search in (item["email"] or "").lower()
                or search in (item["contact_number"] or "").lower()
            ]

        metrics.sort(
            key=lambda item: item["total_revenue"],
            reverse=True,
        )
        return Response({
            "count": len(metrics),
            "results": metrics,
            "churn_model": get_model_status(),
        })


class CustomerIntelligenceSettingsView(APIView):
    document_type = DOCUMENT_TYPE
    permission_classes = [IsAuthenticated]

    def get(self, request):
        settings = CustomerIntelligenceSettings.get_settings()
        return Response({
            "gross_margin_percentage": settings.gross_margin_percentage,
            "expected_relationship_duration": (
                settings.expected_relationship_duration
            ),
            "updated_at": settings.updated_at,
            "updated_by": (
                settings.updated_by.get_username()
                if settings.updated_by else None
            ),
        })

    def patch(self, request):
        if not (request.user.is_staff or request.user.is_superuser):
            return Response(
                {
                    "detail": (
                        "Only administrators can update CLV settings."
                    )
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        settings = CustomerIntelligenceSettings.get_settings()
        margin = request.data.get("gross_margin_percentage")
        duration = request.data.get("expected_relationship_duration")

        if margin is None and duration is None:
            return Response(
                {"error": "Provide at least one setting to update."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            if margin is not None:
                margin = Decimal(str(margin))
                if margin < 0 or margin > 100:
                    raise ValueError(
                        "Gross margin must be between 0 and 100."
                    )
                settings.gross_margin_percentage = margin

            if duration is not None:
                duration = Decimal(str(duration))
                if duration < Decimal("0.1") or duration > Decimal("100"):
                    raise ValueError(
                        "Relationship duration must be between 0.1 and 100 years."
                    )
                settings.expected_relationship_duration = duration

            settings.updated_by = request.user
            settings.save()

        except (InvalidOperation, ValueError) as error:
            return Response(
                {"error": str(error) or "Invalid numeric value."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response({
            "message": "Customer Intelligence settings updated successfully.",
            "gross_margin_percentage": settings.gross_margin_percentage,
            "expected_relationship_duration": (
                settings.expected_relationship_duration
            ),
        })

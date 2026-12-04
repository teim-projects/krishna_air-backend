from .quote_prediction_views import QuoteConversionPredictionView
from django.urls import path
from .customer_intelligence_views import (
    CustomerIntelligenceOverviewView,
    CustomerIntelligenceCustomersView,
    CustomerIntelligenceSettingsView,
)
from .attribution_views import campaign_attribution_demo
from .views import (
    FilterOptionsView,
    SalesOverviewView,
    LeadManagementView,
    CustomerManagementView,
    CustomerIntelligenceView,
    FollowupManagementView,
    ProductServiceView,
    QuotationManagementView,
    InvoiceManagementView,
)

urlpatterns = [
    # Dynamic filter option lists (lead statuses, types, sources, product names)
    path("filter-options/",  FilterOptionsView.as_view(),      name="dashboard-filter-options"),
    # Tab data
    path("sales-overview/",  SalesOverviewView.as_view(),      name="dashboard-sales-overview"),
    path("leads/",           LeadManagementView.as_view(),     name="dashboard-leads"),
    path("customers/",       CustomerManagementView.as_view(), name="dashboard-customers"),
    path(
    "customer-intelligence/",
    CustomerIntelligenceView.as_view(),
    name="dashboard-customer-intelligence"
    ),
    path("followups/",       FollowupManagementView.as_view(), name="dashboard-followups"),
    path("products/",        ProductServiceView.as_view(),     name="dashboard-products"),
    path("quotations/",      QuotationManagementView.as_view(),name="dashboard-quotations"),
    path("invoices/",        InvoiceManagementView.as_view(),  name="dashboard-invoices"),
    
path(
    "campaign-attribution-demo/",
    campaign_attribution_demo,
    name="campaign-attribution-demo",
),
path(
    "quote-conversion-prediction/",
    QuoteConversionPredictionView.as_view(),
    name="quote-conversion-prediction",
),
path(
    "customer-intelligence/overview/",
    CustomerIntelligenceOverviewView.as_view(),
    name="customer-intelligence-overview",
),
path(
    "customer-intelligence/customers/",
    CustomerIntelligenceCustomersView.as_view(),
    name="customer-intelligence-customers",
),
path(
    "customer-intelligence/settings/",
    CustomerIntelligenceSettingsView.as_view(),
    name="customer-intelligence-settings",
),
]

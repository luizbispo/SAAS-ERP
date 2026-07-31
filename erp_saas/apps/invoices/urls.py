from django.urls import path

from .views import InvoiceViewSet
from .webhooks import StripeWebhookView

invoice_list = InvoiceViewSet.as_view({"get": "list", "post": "create"})
invoice_detail = InvoiceViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)
invoice_mark_paid = InvoiceViewSet.as_view({"post": "mark_paid"})
invoice_cancel = InvoiceViewSet.as_view({"post": "cancel"})

urlpatterns = [
    path("budgets/<int:budget_pk>/invoices/", invoice_list, name="budget-invoices-list"),
    path(
        "budgets/<int:budget_pk>/invoices/<int:pk>/",
        invoice_detail,
        name="budget-invoices-detail",
    ),
    path(
        "budgets/<int:budget_pk>/invoices/<int:pk>/mark-paid/",
        invoice_mark_paid,
        name="budget-invoices-mark-paid",
    ),
    path(
        "budgets/<int:budget_pk>/invoices/<int:pk>/cancel/",
        invoice_cancel,
        name="budget-invoices-cancel",
    ),
    path("stripe/webhook/", StripeWebhookView.as_view(), name="stripe-webhook"),
]

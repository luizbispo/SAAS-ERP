from django.contrib import admin

from .models import Invoice


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "budget",
        "amount",
        "currency",
        "status",
        "issue_date",
        "due_date",
        "stripe_invoice_id",
    ]
    list_filter = ["status", "currency"]
    readonly_fields = ["stripe_invoice_id", "stripe_hosted_invoice_url"]

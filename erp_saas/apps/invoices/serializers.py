from rest_framework import serializers

from .models import Invoice


class InvoiceSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source="budget.project.name", read_only=True)

    class Meta:
        model = Invoice
        fields = [
            "id",
            "budget",
            "project_name",
            "issue_date",
            "due_date",
            "amount",
            "currency",
            "status",
            "stripe_invoice_id",
            "stripe_hosted_invoice_url",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "budget",
            "status",
            "stripe_invoice_id",
            "stripe_hosted_invoice_url",
            "created_by",
            "created_at",
            "updated_at",
        ]
        extra_kwargs = {
            "amount": {"required": False},
            "currency": {"required": False},
        }

    def validate(self, attrs):
        if attrs.get("due_date") and attrs.get("issue_date"):
            if attrs["due_date"] < attrs["issue_date"]:
                raise serializers.ValidationError(
                    "A data de vencimento não pode ser anterior à data de emissão."
                )
        return attrs

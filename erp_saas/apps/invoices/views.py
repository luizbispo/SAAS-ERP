from django.shortcuts import get_object_or_404
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from erp_saas.apps.budgets.models import Budget, BudgetStatus
from erp_saas.apps.projects.permissions import can_view_project

from . import services
from .models import Invoice, InvoiceStatus
from .permissions import InvoiceAccessPermission
from .serializers import InvoiceSerializer


class InvoiceViewSet(viewsets.ModelViewSet):
    """Faturas de um orçamento (aninhado em /budgets/{budget_pk}/invoices/).

    Só é possível gerar fatura a partir de um Budget com status APPROVED,
    e só a gestão (ADMIN/MANAGER) pode fazê-lo. Ao criar, tentamos
    espelhar a fatura no Stripe (best-effort — ver invoices/services.py).
    """

    serializer_class = InvoiceSerializer
    permission_classes = [permissions.IsAuthenticated, InvoiceAccessPermission]

    def _get_budget(self):
        return get_object_or_404(Budget, pk=self.kwargs["budget_pk"])

    def get_queryset(self):
        budget = self._get_budget()
        if not can_view_project(self.request.user, budget.project):
            raise PermissionDenied("Você não tem acesso a este orçamento.")
        return Invoice.objects.filter(budget=budget).select_related("budget__project")

    def perform_create(self, serializer):
        budget = self._get_budget()
        user = self.request.user

        if not user.is_management:
            raise PermissionDenied("Apenas administradores ou gerentes emitem faturas.")
        if budget.status != BudgetStatus.APPROVED:
            raise ValidationError(
                "Só é possível gerar fatura a partir de um orçamento aprovado (APPROVED)."
            )

        amount = serializer.validated_data.get("amount") or budget.total_amount
        invoice = serializer.save(
            budget=budget,
            amount=amount,
            currency=serializer.validated_data.get("currency") or budget.currency,
            created_by=user,
        )
        services.create_stripe_invoice(invoice)

    @action(detail=True, methods=["post"])
    def mark_paid(self, request, pk=None, budget_pk=None):
        invoice = self.get_object()
        if not request.user.is_management:
            raise PermissionDenied("Apenas administradores ou gerentes podem confirmar pagamento.")
        invoice.status = InvoiceStatus.PAID
        invoice.save(update_fields=["status", "updated_at"])
        return Response(InvoiceSerializer(invoice).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None, budget_pk=None):
        invoice = self.get_object()
        if not request.user.is_management:
            raise PermissionDenied("Apenas administradores ou gerentes podem cancelar a fatura.")
        if invoice.status == InvoiceStatus.PAID:
            return Response(
                {"detail": "Uma fatura já paga não pode ser cancelada."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        invoice.status = InvoiceStatus.CANCELED
        invoice.save(update_fields=["status", "updated_at"])
        return Response(InvoiceSerializer(invoice).data)

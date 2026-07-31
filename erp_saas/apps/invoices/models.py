from decimal import Decimal

from django.conf import settings
from django.db import models

from erp_saas.apps.budgets.models import Budget


class InvoiceStatus(models.TextChoices):
    PENDING = "PENDING", "Pendente"
    PAID = "PAID", "Paga"
    OVERDUE = "OVERDUE", "Vencida"
    CANCELED = "CANCELED", "Cancelada"


class Invoice(models.Model):
    """Fatura gerada a partir de um orçamento aprovado.

    A integração com Stripe é opcional e "pluga por fora": se
    STRIPE_API_KEY estiver configurada, `services.create_stripe_invoice`
    cria a fatura correspondente no Stripe (modo teste) e preenche
    `stripe_invoice_id`; os webhooks do Stripe atualizam `status` daqui
    pra frente automaticamente (ver invoices/webhooks.py).
    """

    budget = models.ForeignKey(Budget, on_delete=models.PROTECT, related_name="invoices")
    issue_date = models.DateField()
    due_date = models.DateField()
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="BRL")
    status = models.CharField(
        max_length=20, choices=InvoiceStatus.choices, default=InvoiceStatus.PENDING
    )
    stripe_invoice_id = models.CharField(max_length=100, blank=True)
    stripe_hosted_invoice_url = models.URLField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-issue_date"]

    def __str__(self) -> str:  # pragma: no cover
        return f"Fatura #{self.pk} - {self.budget.project} ({self.get_status_display()})"

    @property
    def project(self):
        return self.budget.project

    @classmethod
    def default_amount_for(cls, budget: Budget) -> Decimal:
        return budget.total_amount

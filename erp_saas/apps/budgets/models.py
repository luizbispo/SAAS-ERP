from decimal import Decimal

from django.conf import settings
from django.db import models

from erp_saas.apps.projects.models import Project


class BudgetStatus(models.TextChoices):
    DRAFT = "DRAFT", "Rascunho"
    APPROVED = "APPROVED", "Aprovado"
    REJECTED = "REJECTED", "Rejeitado"


class Budget(models.Model):
    """Orçamento de um projeto, composto por itens (BudgetItem).

    Fluxo: o escritório monta o orçamento em DRAFT (editável); quando
    pronto, o cliente vinculado ao projeto (ou a própria gestão) aprova ou
    rejeita. Só orçamentos APPROVED podem gerar uma Invoice (ver app
    invoices).
    """

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="budgets")
    title = models.CharField(max_length=200, blank=True)
    currency = models.CharField(max_length=3, default="BRL")
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(
        max_length=20, choices=BudgetStatus.choices, default=BudgetStatus.DRAFT
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        help_text="Quem aprovou ou rejeitou o orçamento.",
    )
    decided_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:  # pragma: no cover
        return f"Orçamento #{self.pk} - {self.project}"

    def recalculate_total(self, save: bool = True) -> Decimal:
        total = self.items.aggregate(total=models.Sum("subtotal"))["total"] or Decimal("0.00")
        self.total_amount = total
        if save:
            self.save(update_fields=["total_amount", "updated_at"])
        return total


class BudgetItem(models.Model):
    """Item/linha do orçamento (ex.: "Levantamento topográfico", 40h x R$ preço)."""

    budget = models.ForeignKey(Budget, on_delete=models.CASCADE, related_name="items")
    description = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("1.00"))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, editable=False)

    class Meta:
        ordering = ["id"]

    def save(self, *args, **kwargs):
        self.subtotal = (self.quantity or Decimal("0")) * (self.unit_price or Decimal("0"))
        super().save(*args, **kwargs)

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.description} ({self.budget_id})"

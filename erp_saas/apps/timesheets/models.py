from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from erp_saas.apps.projects.models import Project


class TimeEntry(models.Model):
    """Apontamento de horas de um usuário em um projeto.

    Dado de custo interno do escritório — diferente de Document/Budget, o
    cliente (papel CLIENT) nunca tem acesso a timesheets (ver permissions.py).
    """

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="time_entries")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="time_entries"
    )
    date = models.DateField()
    hours = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01")), MaxValueValidator(Decimal("24.00"))],
    )
    description = models.CharField(max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        verbose_name = "Apontamento de horas"
        verbose_name_plural = "Apontamentos de horas"

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.user} - {self.project} - {self.date} ({self.hours}h)"

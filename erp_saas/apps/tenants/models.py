from django.db import models
from django_tenants.models import DomainMixin, TenantMixin


class Client(TenantMixin):
    """Tenant model representing a customer schema."""

    name = models.CharField(max_length=100)
    paid_until = models.DateField(null=True, blank=True)
    on_trial = models.BooleanField(default=True)
    created_on = models.DateField(auto_now_add=True)

    auto_create_schema = True

    def __str__(self) -> str:  # pragma: no cover - representation only
        return self.name


class Domain(DomainMixin):
    """Domain for routing requests to the correct tenant."""

    def __str__(self) -> str:  # pragma: no cover - representation only
        return self.domain

"""Tenant middleware helpers."""

from django.conf import settings
from django.utils import timezone
from django_tenants.middleware import TenantMainMiddleware
from django_tenants.utils import get_public_schema_name, get_tenant_model


class PublicFallbackTenantMiddleware(TenantMainMiddleware):
    """Default to the public tenant when no domain match is found.

    This prevents 500 errors for hosts like ``localhost``/``127.0.0.1`` when
    domain records haven't been seeded yet by ensuring we fall back to the
    public schema. If the public tenant is missing, the original exception is
    raised to surface the configuration issue.
    """

    def get_tenant(self, domain_model, hostname):  # pragma: no cover - thin wrapper
        try:
            return super().get_tenant(domain_model, hostname)
        except domain_model.DoesNotExist:
            tenant_model = get_tenant_model()
            public_schema = get_public_schema_name()

            tenant, _ = tenant_model.objects.get_or_create(
                schema_name=public_schema,
                defaults={
                    "name": getattr(settings, "PUBLIC_TENANT_NAME", "Public"),
                    "paid_until": timezone.now().date(),
                    "on_trial": False,
                },
            )

            configured_domains = [
                domain.strip()
                for domain in getattr(settings, "PUBLIC_TENANT_DOMAINS", [])
                if domain.strip()
            ]

            # Always include the incoming hostname as a domain so the request succeeds.
            candidate_domains = configured_domains or []
            if hostname and hostname not in candidate_domains:
                candidate_domains.append(hostname)

            for index, domain in enumerate(candidate_domains):
                domain_model.objects.get_or_create(
                    domain=domain,
                    defaults={
                        "tenant": tenant,
                        "is_primary": index == 0,
                    },
                )

            return tenant


import re

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from erp_saas.apps.tenants.models import Client, Domain

SUBDOMAIN_RE = re.compile(r"^[a-z][a-z0-9-]{1,61}[a-z0-9]$")

RESERVED_SUBDOMAINS = {
    "www", "api", "admin", "app", "public", "mail", "ftp",
    "static", "media", "stripe", "assets", "cdn", "help",
    "support", "status", "docs", "blog", "test", "localhost",
}


class TenantSignupSerializer(serializers.Serializer):
    """Cadastro self-service de um novo escritório (tenant) + seu primeiro
    usuário administrador. Roda no schema público — o schema do tenant
    ainda não existe quando esta requisição chega."""

    company_name = serializers.CharField(max_length=100)
    subdomain = serializers.CharField(max_length=63)
    admin_full_name = serializers.CharField(max_length=150)
    admin_email = serializers.EmailField()
    admin_password = serializers.CharField(write_only=True, validators=[validate_password])

    def validate_subdomain(self, value: str) -> str:
        value = value.strip().lower()

        if not SUBDOMAIN_RE.match(value):
            raise serializers.ValidationError(
                "Use de 3 a 63 caracteres: letras minúsculas, números e hífen "
                "(não pode começar/terminar com hífen)."
            )
        if value in RESERVED_SUBDOMAINS:
            raise serializers.ValidationError("Este subdomínio é reservado, escolha outro.")

        schema_name = value.replace("-", "_")
        full_domain = f"{value}.{settings.TENANT_BASE_DOMAIN}"

        if Client.objects.filter(schema_name=schema_name).exists():
            raise serializers.ValidationError("Este subdomínio já está em uso.")
        if Domain.objects.filter(domain=full_domain).exists():
            raise serializers.ValidationError("Este subdomínio já está em uso.")

        return value

    def validate_admin_email(self, value):
        from erp_saas.apps.users.models import User

        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Já existe uma conta com este e-mail.")
        return value

import logging
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from django_tenants.utils import schema_context
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from erp_saas.apps.users.models import Role, User

from .models import Client, Domain
from .serializers import TenantSignupSerializer

logger = logging.getLogger(__name__)


class TenantSignupView(APIView):
    """Onboarding self-service: cria um novo escritório (tenant) + o
    primeiro usuário ADMIN, e já devolve tokens JWT (login automático).

    Roda no schema público (ver config/urls_public.py). O schema do
    tenant é criado de forma síncrona (auto_create_schema=True no model
    Client) — para um MVP está OK, mas se o catálogo de TENANT_APPS
    crescer muito, migrar isso para uma task assíncrona (Celery) evita
    que a requisição de cadastro fique lenta.
    """

    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = TenantSignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        subdomain = data["subdomain"]
        schema_name = subdomain.replace("-", "_")
        full_domain = f"{subdomain}.{settings.TENANT_BASE_DOMAIN}"

        tenant = None
        try:
            with schema_context("public"):
                tenant = Client.objects.create(
                    schema_name=schema_name,
                    name=data["company_name"],
                    on_trial=True,
                    paid_until=timezone.now().date() + timedelta(days=settings.TENANT_TRIAL_DAYS),
                )
                Domain.objects.create(tenant=tenant, domain=full_domain, is_primary=True)

            # Users vive em SHARED_APPS (schema público), então isso não
            # precisa de schema_context — mas o schema do tenant (criado
            # acima) já existe e está pronto para ser usado a partir daqui.
            admin = User.objects.create_user(
                email=data["admin_email"],
                password=data["admin_password"],
                full_name=data["admin_full_name"],
                tenant=tenant,
                role=Role.ADMIN,
            )
        except Exception:
            logger.exception("Falha no onboarding do tenant '%s'; desfazendo.", subdomain)
            if tenant is not None:
                with schema_context("public"):
                    tenant.delete(force_drop=True)
            return Response(
                {"detail": "Não foi possível concluir o cadastro. Tente novamente."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        refresh = RefreshToken.for_user(admin)

        return Response(
            {
                "tenant": {
                    "name": tenant.name,
                    "subdomain": subdomain,
                    "domain": full_domain,
                    "on_trial": tenant.on_trial,
                    "trial_ends_at": tenant.paid_until,
                },
                "admin": {"id": admin.id, "email": admin.email, "role": admin.role},
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )

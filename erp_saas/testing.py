"""Infraestrutura de testes compartilhada por todos os apps.

TenantAPITestCase cria um tenant de teste real (schema Postgres próprio,
via django_tenants.test.cases.TenantTestCase) e expõe helpers para criar
usuários de cada papel e obter um APIClient autenticado, já apontando
para o domínio do tenant de teste.
"""

from django_tenants.test.cases import TenantTestCase
from django_tenants.utils import schema_context
from rest_framework.test import APIClient

from erp_saas.apps.users.models import Role, User


def delete_tenant_safely(tenant):
    """Apaga um tenant de teste sem esbarrar no bug de cascade cross-schema.

    Users é SHARED_APPS mas tem FKs reversas para models de TENANT_APPS
    (ProjectMember, managed_projects etc.). Apagar o tenant direto do
    schema público faz o Django tentar checar essas tabelas fora do
    search_path certo. Por isso apagamos os Users do tenant primeiro, a
    partir do schema DELE, e só então apagamos o tenant.
    """
    with schema_context(tenant.schema_name):
        User.objects.filter(tenant=tenant).delete()
    with schema_context("public"):
        tenant.delete(force_drop=True)


class TenantAPITestCase(TenantTestCase):
    """TestCase base: um tenant de teste (schema isolado) por classe de teste."""

    @classmethod
    def get_test_tenant_domain(cls):
        # django_tenants usa isso tanto para criar o Domain quanto para
        # popular ALLOWED_HOSTS durante o teste.
        return "tenant.test.com"

    def make_user(self, email, role=Role.ENGINEER, password="Senha123!", **extra):
        return User.objects.create_user(
            email=email, password=password, tenant=self.tenant, role=role, **extra
        )

    def api_client(self, user=None):
        """APIClient já com o Host do tenant de teste e, opcionalmente,
        autenticado como `user` (via force_authenticate — não faz round-trip
        de login/JWT real, o que deixa os testes rápidos)."""
        client = APIClient(HTTP_HOST=self.domain.domain)
        if user is not None:
            client.force_authenticate(user=user)
        return client

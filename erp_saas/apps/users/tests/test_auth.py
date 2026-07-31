from django_tenants.test.cases import TenantTestCase
from rest_framework import status
from rest_framework.test import APIClient

from erp_saas.apps.tenants.models import Client as TenantClient
from erp_saas.apps.tenants.models import Domain
from erp_saas.apps.users.models import Role, User
from erp_saas.testing import TenantAPITestCase


class RegistrationLoginTests(TenantAPITestCase):
    def test_register_creates_user_with_default_role_engineer(self):
        client = APIClient(HTTP_HOST=self.domain.domain)
        response = client.post(
            "/api/auth/register/",
            {"email": "novo@acme.com", "password": "SenhaForte123!", "full_name": "Novo"},
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED, response.data
        assert response.data["role"] == Role.ENGINEER
        assert User.objects.get(email="novo@acme.com").tenant_id == self.tenant.id

    def test_cannot_self_register_as_admin(self):
        client = APIClient(HTTP_HOST=self.domain.domain)
        response = client.post(
            "/api/auth/register/",
            {"email": "hacker@acme.com", "password": "SenhaForte123!", "role": Role.ADMIN},
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_full_login_flow_returns_working_jwt(self):
        """Único teste que faz o round-trip real de login (os demais usam
        force_authenticate para ficarem rápidos) — garante que o par
        usuário/senha -> JWT -> endpoint autenticado funciona de ponta a ponta."""
        self.make_user("real@acme.com", password="SenhaReal123!")
        client = APIClient(HTTP_HOST=self.domain.domain)

        login = client.post(
            "/api/auth/login/",
            {"email": "real@acme.com", "password": "SenhaReal123!"},
            format="json",
        )
        assert login.status_code == status.HTTP_200_OK
        access = login.data["access"]

        client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        me = client.get("/api/users/me/")
        assert me.status_code == status.HTTP_200_OK
        assert me.data["email"] == "real@acme.com"

    def test_login_with_wrong_password_fails(self):
        self.make_user("real2@acme.com", password="SenhaReal123!")
        client = APIClient(HTTP_HOST=self.domain.domain)
        response = client.post(
            "/api/auth/login/",
            {"email": "real2@acme.com", "password": "senhaerrada"},
            format="json",
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class UserRBACTests(TenantAPITestCase):
    def test_regular_user_cannot_list_admin_users_endpoint(self):
        engineer = self.make_user("eng@acme.com", role=Role.ENGINEER)
        response = self.api_client(engineer).get("/api/admin/users/")
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_admin_can_list_and_create_users(self):
        admin = self.make_user("admin@acme.com", role=Role.ADMIN)
        client = self.api_client(admin)

        response = client.post(
            "/api/admin/users/",
            {"email": "criado@acme.com", "full_name": "Criado", "role": Role.MANAGER},
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED, response.data

        listing = client.get("/api/admin/users/")
        assert listing.status_code == status.HTTP_200_OK
        emails = {u["email"] for u in listing.data}
        assert {"admin@acme.com", "criado@acme.com"} <= emails

    def test_manager_role_also_has_admin_access(self):
        manager = self.make_user("manager@acme.com", role=Role.MANAGER)
        response = self.api_client(manager).get("/api/admin/users/")
        assert response.status_code == status.HTTP_200_OK

    def test_user_can_update_own_profile_but_not_own_role(self):
        engineer = self.make_user("selfedit@acme.com", role=Role.ENGINEER)
        client = self.api_client(engineer)

        response = client.patch(
            "/api/users/me/", {"full_name": "Nome Novo", "role": Role.ADMIN}, format="json"
        )
        assert response.status_code == status.HTTP_200_OK
        engineer.refresh_from_db()
        assert engineer.full_name == "Nome Novo"
        assert engineer.role == Role.ENGINEER  # role não mudou, apesar da tentativa


class TenantIsolationTests(TenantTestCase):
    """Dois tenants distintos nunca devem enxergar os usuários um do outro,
    mesmo Users sendo uma tabela compartilhada (SHARED_APPS)."""

    @classmethod
    def get_test_tenant_domain(cls):
        return "tenant-a.test.com"

    def test_admin_users_endpoint_is_scoped_to_its_own_tenant(self):
        from django.conf import settings
        from django_tenants.utils import schema_context

        with schema_context("public"):
            tenant_b = TenantClient(schema_name="tenant_b_test")
            tenant_b.save()
            Domain.objects.create(tenant=tenant_b, domain="tenant-b.test.com", is_primary=True)
        settings.ALLOWED_HOSTS.append("tenant-b.test.com")

        admin_a = User.objects.create_user(
            email="admin@a.com", password="Senha123!", tenant=self.tenant, role=Role.ADMIN
        )
        User.objects.create_user(
            email="user@b.com", password="Senha123!", tenant=tenant_b, role=Role.ENGINEER
        )

        client = APIClient(HTTP_HOST=self.domain.domain)
        client.force_authenticate(user=admin_a)
        response = client.get("/api/admin/users/")

        assert response.status_code == status.HTTP_200_OK
        emails = {u["email"] for u in response.data}
        assert emails == {"admin@a.com"}

        with schema_context(tenant_b.schema_name):
            User.objects.filter(tenant=tenant_b).delete()
        with schema_context("public"):
            tenant_b.delete(force_drop=True)
        settings.ALLOWED_HOSTS.remove("tenant-b.test.com")

from django.test import TransactionTestCase
from rest_framework import status
from rest_framework.test import APIClient

from erp_saas.apps.tenants.models import Client as TenantClient
from erp_saas.apps.tenants.models import Domain
from erp_saas.apps.users.models import Role
from erp_saas.testing import delete_tenant_safely


def _signup_payload(**overrides):
    payload = {
        "company_name": "Acme Engenharia",
        "subdomain": "acme-teste",
        "admin_full_name": "Fundador",
        "admin_email": "fundador@acmeteste.com",
        "admin_password": "SenhaForte123!",
    }
    payload.update(overrides)
    return payload


class TenantSignupTests(TransactionTestCase):
    reset_sequences = False
    def setUp(self):
        self.client_api = APIClient(HTTP_HOST="localhost")

    def tearDown(self):
        # Limpa qualquer tenant criado durante o teste, pra não vazar entre
        # métodos de teste (mesmo banco de teste é reaproveitado via --reuse-db).
        for tenant in TenantClient.objects.exclude(schema_name="public"):
            delete_tenant_safely(tenant)

    def test_signup_creates_tenant_with_working_login_and_admin_role(self):
        response = self.client_api.post("/api/signup/", _signup_payload(), format="json")
        assert response.status_code == status.HTTP_201_CREATED, response.data
        assert response.data["tenant"]["domain"] == "acme-teste.localhost"
        assert response.data["admin"]["role"] == Role.ADMIN
        assert "access" in response.data and "refresh" in response.data

        assert Domain.objects.filter(domain="acme-teste.localhost").exists()

        # o token retornado já funciona imediatamente no domínio do novo tenant
        tenant_client = APIClient(HTTP_HOST="acme-teste.localhost")
        tenant_client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        me = tenant_client.get("/api/users/me/")
        assert me.status_code == status.HTTP_200_OK
        assert me.data["role"] == Role.ADMIN

    def test_admin_can_create_project_immediately_after_signup(self):
        response = self.client_api.post("/api/signup/", _signup_payload(), format="json")
        access = response.data["access"]

        tenant_client = APIClient(HTTP_HOST="acme-teste.localhost")
        tenant_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        project = tenant_client.post("/api/projects/", {"name": "Primeiro Projeto"}, format="json")
        assert project.status_code == status.HTTP_201_CREATED

    def test_duplicate_subdomain_is_rejected(self):
        first = self.client_api.post("/api/signup/", _signup_payload(), format="json")
        assert first.status_code == status.HTTP_201_CREATED

        second = self.client_api.post(
            "/api/signup/",
            _signup_payload(admin_email="outro@email.com"),
            format="json",
        )
        assert second.status_code == status.HTTP_400_BAD_REQUEST
        assert "subdomain" in second.data

    def test_reserved_subdomain_is_rejected(self):
        response = self.client_api.post(
            "/api/signup/", _signup_payload(subdomain="admin"), format="json"
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_invalid_subdomain_format_is_rejected(self):
        for bad in ["ab", "-comeca-com-hifen", "tem_underscore", "termina-com-hifen-"]:
            response = self.client_api.post(
                "/api/signup/",
                _signup_payload(subdomain=bad, admin_email=f"{abs(hash(bad))}@x.com"),
                format="json",
            )
            assert response.status_code == status.HTTP_400_BAD_REQUEST, bad

    def test_subdomain_is_normalized_to_lowercase(self):
        response = self.client_api.post(
            "/api/signup/", _signup_payload(subdomain="Acme-Teste"), format="json"
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["tenant"]["subdomain"] == "acme-teste"

    def test_weak_password_is_rejected(self):
        response = self.client_api.post(
            "/api/signup/", _signup_payload(admin_password="123"), format="json"
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "admin_password" in response.data

    def test_failed_signup_does_not_leave_orphan_tenant(self):
        before = TenantClient.objects.exclude(schema_name="public").count()

        response = self.client_api.post(
            "/api/signup/", _signup_payload(admin_password="123"), format="json"
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        after = TenantClient.objects.exclude(schema_name="public").count()
        assert after == before

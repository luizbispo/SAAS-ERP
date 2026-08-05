from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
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


class PasswordResetTests(TenantAPITestCase):
    def _confirm_link_params(self, user):
        """Extrai uid/token do link mandado por e-mail, sem depender do
        formato exato da mensagem — só do link em si."""
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        return uid, token

    def test_request_for_existing_email_sends_email_and_returns_200(self):
        user = self.make_user("existente@acme.com", password="SenhaAntiga123!")
        client = APIClient(HTTP_HOST=self.domain.domain)

        response = client.post(
            "/api/auth/password-reset/", {"email": "existente@acme.com"}, format="json"
        )

        assert response.status_code == status.HTTP_200_OK
        assert len(mail.outbox) == 1
        assert user.email in mail.outbox[0].to
        assert "/reset-password?uid=" in mail.outbox[0].body

    def test_request_for_unknown_email_still_returns_200_and_sends_nothing(self):
        client = APIClient(HTTP_HOST=self.domain.domain)

        response = client.post(
            "/api/auth/password-reset/", {"email": "nao-existe@acme.com"}, format="json"
        )

        # Não revela se o e-mail existe ou não — resposta idêntica ao caso acima.
        assert response.status_code == status.HTTP_200_OK
        assert len(mail.outbox) == 0

    def test_confirm_with_valid_token_changes_password(self):
        user = self.make_user("reset-me@acme.com", password="SenhaAntiga123!")
        uid, token = self._confirm_link_params(user)
        client = APIClient(HTTP_HOST=self.domain.domain)

        response = client.post(
            "/api/auth/password-reset/confirm/",
            {"uid": uid, "token": token, "new_password": "SenhaNovaForte456!"},
            format="json",
        )
        assert response.status_code == status.HTTP_204_NO_CONTENT

        login = client.post(
            "/api/auth/login/",
            {"email": "reset-me@acme.com", "password": "SenhaNovaForte456!"},
            format="json",
        )
        assert login.status_code == status.HTTP_200_OK

    def test_confirm_with_invalid_token_is_rejected(self):
        user = self.make_user("bad-token@acme.com", password="SenhaAntiga123!")
        uid, _ = self._confirm_link_params(user)
        client = APIClient(HTTP_HOST=self.domain.domain)

        response = client.post(
            "/api/auth/password-reset/confirm/",
            {"uid": uid, "token": "token-invalido", "new_password": "SenhaNovaForte456!"},
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_confirm_with_garbage_uid_is_rejected(self):
        client = APIClient(HTTP_HOST=self.domain.domain)

        response = client.post(
            "/api/auth/password-reset/confirm/",
            {"uid": "lixo-invalido", "token": "qualquer", "new_password": "SenhaNovaForte456!"},
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_token_is_single_use(self):
        """O token muda o hash da senha ao ser consumido, então reaproveitar
        o mesmo link depois falha — comportamento herdado do
        PasswordResetTokenGenerator do Django."""
        user = self.make_user("single-use@acme.com", password="SenhaAntiga123!")
        uid, token = self._confirm_link_params(user)
        client = APIClient(HTTP_HOST=self.domain.domain)

        first = client.post(
            "/api/auth/password-reset/confirm/",
            {"uid": uid, "token": token, "new_password": "SenhaNovaForte456!"},
            format="json",
        )
        assert first.status_code == status.HTTP_204_NO_CONTENT

        second = client.post(
            "/api/auth/password-reset/confirm/",
            {"uid": uid, "token": token, "new_password": "OutraSenha789!"},
            format="json",
        )
        assert second.status_code == status.HTTP_400_BAD_REQUEST


class UserInviteTests(TenantAPITestCase):
    def test_admin_created_user_starts_with_unusable_password_and_gets_invite_email(self):
        admin = self.make_user("admin-invite@acme.com", role=Role.ADMIN)
        client = self.api_client(admin)

        response = client.post(
            "/api/admin/users/",
            {"email": "convidado@acme.com", "full_name": "Convidado", "role": Role.ENGINEER},
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED, response.data

        invited = User.objects.get(email="convidado@acme.com")
        assert not invited.has_usable_password()
        assert len(mail.outbox) == 1
        assert invited.email in mail.outbox[0].to
        assert "convidado" in mail.outbox[0].subject.lower() or "convite" in mail.outbox[0].body.lower()

    def test_invited_user_can_set_password_via_the_link_and_then_log_in(self):
        admin = self.make_user("admin-invite2@acme.com", role=Role.ADMIN)
        client = self.api_client(admin)
        client.post(
            "/api/admin/users/",
            {"email": "convidado2@acme.com", "full_name": "Convidado Dois", "role": Role.ENGINEER},
            format="json",
        )
        invited = User.objects.get(email="convidado2@acme.com")

        uid = urlsafe_base64_encode(force_bytes(invited.pk))
        token = default_token_generator.make_token(invited)
        anon_client = APIClient(HTTP_HOST=self.domain.domain)

        confirm = anon_client.post(
            "/api/auth/password-reset/confirm/",
            {"uid": uid, "token": token, "new_password": "SenhaDoConvidado123!"},
            format="json",
        )
        assert confirm.status_code == status.HTTP_204_NO_CONTENT

        login = anon_client.post(
            "/api/auth/login/",
            {"email": "convidado2@acme.com", "password": "SenhaDoConvidado123!"},
            format="json",
        )
        assert login.status_code == status.HTTP_200_OK

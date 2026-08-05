from django.test import TransactionTestCase
from django_tenants.utils import schema_context
from rest_framework import status

from erp_saas.apps.tenants.models import Client as TenantClient
from erp_saas.apps.tenants.models import Domain
from erp_saas.apps.users.models import Role
from erp_saas.testing import TenantAPITestCase, delete_tenant_safely

from ..models import AuditAction, AuditLogEntry


class AuditTrailSignalTests(TenantAPITestCase):
    def test_creating_a_project_logs_a_created_entry(self):
        admin = self.make_user("admin@acme.com", role=Role.ADMIN)
        client = self.api_client(admin)

        response = client.post("/api/projects/", {"name": "Projeto Auditado"}, format="json")
        assert response.status_code == status.HTTP_201_CREATED, response.data

        entry = AuditLogEntry.objects.get(
            model_name="project", object_id=str(response.data["id"])
        )
        assert entry.action == AuditAction.CREATED
        assert entry.app_label == "projects"
        assert entry.user_id == admin.id
        assert entry.snapshot["name"] == "Projeto Auditado"

    def test_updating_a_project_logs_an_updated_entry(self):
        admin = self.make_user("admin2@acme.com", role=Role.ADMIN)
        client = self.api_client(admin)

        created = client.post("/api/projects/", {"name": "Original"}, format="json")
        project_id = created.data["id"]

        response = client.patch(
            f"/api/projects/{project_id}/", {"name": "Renomeado"}, format="json"
        )
        assert response.status_code == status.HTTP_200_OK

        entries = AuditLogEntry.objects.filter(
            model_name="project", object_id=str(project_id)
        ).order_by("created_at")
        actions = list(entries.values_list("action", flat=True))
        assert actions == [AuditAction.CREATED, AuditAction.UPDATED]
        assert entries.last().snapshot["name"] == "Renomeado"

    def test_deleting_a_project_logs_a_deleted_entry(self):
        admin = self.make_user("admin3@acme.com", role=Role.ADMIN)
        client = self.api_client(admin)

        created = client.post("/api/projects/", {"name": "Pra excluir"}, format="json")
        project_id = created.data["id"]

        response = client.delete(f"/api/projects/{project_id}/")
        assert response.status_code == status.HTTP_204_NO_CONTENT

        entry = AuditLogEntry.objects.get(
            model_name="project", object_id=str(project_id), action=AuditAction.DELETED
        )
        assert entry.snapshot["name"] == "Pra excluir"

    def test_action_by_anonymous_or_system_context_logs_null_user(self):
        # Sem contexto de requisição (ex.: criado direto no shell/migração):
        # a trilha continua existindo, só sem usuário atribuído.
        from erp_saas.apps.projects.models import Project

        project = Project.objects.create(name="Criado fora de uma requisição")

        entry = AuditLogEntry.objects.get(model_name="project", object_id=str(project.id))
        assert entry.user_id is None


class AuditLogAPITests(TenantAPITestCase):
    def test_non_management_cannot_list_audit_log(self):
        engineer = self.make_user("eng@acme.com", role=Role.ENGINEER)
        response = self.api_client(engineer).get("/api/audit-log/")
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_management_can_list_and_filter_audit_log(self):
        admin = self.make_user("admin4@acme.com", role=Role.ADMIN)
        client = self.api_client(admin)

        created = client.post("/api/projects/", {"name": "Filtrável"}, format="json")
        project_id = created.data["id"]

        response = client.get("/api/audit-log/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1

        filtered = client.get(
            f"/api/audit-log/?model_name=project&object_id={project_id}&action=CREATED"
        )
        assert filtered.status_code == status.HTTP_200_OK
        assert len(filtered.data) == 1
        assert filtered.data[0]["user_email"] == "admin4@acme.com"


class AuditTrailTenantIsolationTests(TransactionTestCase):
    """A trilha de auditoria vive em TENANT_APPS — isolamento por schema
    Postgres, igual aos demais models de negócio (ver CLAUDE.md).

    `TransactionTestCase` (não `TenantTestCase`/`TestCase`), de propósito:
    o teste cria e apaga schemas de verdade (DDL real) dentro do próprio
    método — envolver isso numa transação atômica (o que `TestCase` faz
    por padrão) faz o Postgres reclamar de "pending trigger events" ao
    tentar `DROP SCHEMA` com inserts pendentes de commit na mesma
    transação (pitfall #2 do CLAUDE.md; aconteceu de verdade ao escrever
    este teste — até um insert trivial em `audit_auditlogentry`, com FK
    nullable, já é suficiente pra disparar isso)."""

    def test_audit_entries_never_leak_across_tenants(self):
        with schema_context("public"):
            tenant_a = TenantClient(schema_name="audit_tenant_a_test")
            tenant_a.save()
            Domain.objects.create(
                tenant=tenant_a, domain="audit-tenant-a.test.com", is_primary=True
            )
            tenant_b = TenantClient(schema_name="audit_tenant_b_test")
            tenant_b.save()
            Domain.objects.create(
                tenant=tenant_b, domain="audit-tenant-b.test.com", is_primary=True
            )

        try:
            with schema_context(tenant_a.schema_name):
                AuditLogEntry.objects.create(
                    app_label="projects",
                    model_name="project",
                    object_id="1",
                    action=AuditAction.CREATED,
                    snapshot={"name": "Projeto A"},
                )

            with schema_context(tenant_b.schema_name):
                AuditLogEntry.objects.create(
                    app_label="projects",
                    model_name="project",
                    object_id="1",
                    action=AuditAction.CREATED,
                    snapshot={"name": "Projeto B"},
                )
                assert AuditLogEntry.objects.count() == 1
                assert AuditLogEntry.objects.get().snapshot["name"] == "Projeto B"

            with schema_context(tenant_a.schema_name):
                assert AuditLogEntry.objects.count() == 1
                assert AuditLogEntry.objects.get().snapshot["name"] == "Projeto A"
        finally:
            delete_tenant_safely(tenant_a)
            delete_tenant_safely(tenant_b)

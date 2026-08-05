import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError

from erp_saas.apps.budgets.models import Budget, BudgetItem
from erp_saas.apps.documents.models import Document
from erp_saas.apps.projects.models import Project
from erp_saas.apps.users.models import Role, User
from erp_saas.testing import TenantAPITestCase


class BackupTenantTests(TenantAPITestCase):
    def test_backup_writes_a_json_file_with_expected_records(self):
        self.make_user("membro@acme.com", role=Role.ENGINEER)
        project = Project.objects.create(name="Projeto de backup")
        Document.objects.create(project=project, title="Planta", created_by=None)

        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "backup.json"
            call_command("backup_tenant", self.tenant.schema_name, output=str(output))

            assert output.exists()
            records = json.loads(output.read_text(encoding="utf-8"))

        model_names = {r["model"] for r in records}
        assert "tenants.client" in model_names
        assert "tenants.domain" in model_names
        assert "users.user" in model_names
        assert "projects.project" in model_names
        assert "documents.document" in model_names

        project_records = [r for r in records if r["model"] == "projects.project"]
        assert project_records[0]["fields"]["name"] == "Projeto de backup"

    def test_backup_fails_for_unknown_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "backup.json"
            with self.assertRaises(CommandError):
                call_command("backup_tenant", "schema-que-nao-existe", output=str(output))


class RestoreTenantTests(TenantAPITestCase):
    def test_restore_round_trips_data_after_it_was_wiped(self):
        self.make_user("membro2@acme.com", role=Role.ENGINEER, full_name="Membro Dois")
        project = Project.objects.create(name="Projeto original", description="Descrição original")
        budget = Budget.objects.create(project=project, title="Orçamento original")
        BudgetItem.objects.create(budget=budget, description="Item", quantity=2, unit_price=100)
        budget.recalculate_total()

        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "backup.json"
            call_command("backup_tenant", self.tenant.schema_name, output=str(output))

            # Simula perda de dados: apaga tudo do schema do tenant (menos o
            # próprio tenant/schema, que precisa continuar existindo — ver
            # docstring de restore_tenant sobre o escopo do comando).
            BudgetItem.objects.all().delete()
            Budget.objects.all().delete()
            Project.objects.all().delete()
            User.objects.filter(tenant=self.tenant, email="membro2@acme.com").delete()

            assert not Project.objects.filter(name="Projeto original").exists()

            call_command("restore_tenant", str(output), yes=True)

        restored_project = Project.objects.get(name="Projeto original")
        assert restored_project.description == "Descrição original"

        restored_budget = Budget.objects.get(project=restored_project)
        assert restored_budget.title == "Orçamento original"
        assert restored_budget.items.count() == 1
        assert str(restored_budget.total_amount) == "200.00"

        assert User.objects.filter(
            tenant=self.tenant, email="membro2@acme.com", full_name="Membro Dois"
        ).exists()

    def test_restore_requires_the_target_tenant_to_already_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "backup.json"
            call_command("backup_tenant", self.tenant.schema_name, output=str(output))

            content = output.read_text(encoding="utf-8")
            content = content.replace(self.tenant.schema_name, "schema-que-nao-existe")
            tampered = Path(tmp) / "tampered.json"
            tampered.write_text(content, encoding="utf-8")

            with self.assertRaises(CommandError):
                call_command("restore_tenant", str(tampered), yes=True)

    def test_restore_without_yes_asks_for_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "backup.json"
            call_command("backup_tenant", self.tenant.schema_name, output=str(output))

            with patch("builtins.input", return_value="nao"):
                call_command("restore_tenant", str(output))
            # Resposta diferente de "sim" cancela sem erro — não há
            # asserção de estado aqui, só confirma que não levanta exceção
            # nem exige --yes pra rodar em modo interativo.

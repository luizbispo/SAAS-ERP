"""Exporta todos os dados de um tenant (metadados + usuários + registros de
negócio) pra um único arquivo JSON, restaurável depois com `restore_tenant`.

Uso:
    python manage.py backup_tenant acme
    python manage.py backup_tenant acme --output backups/acme.json

O que entra no backup:
- `Client` (o próprio tenant) e seus `Domain`(s) — schema público.
- `User`s do tenant — schema público, filtrados por `tenant_id`.
- Todos os registros de negócio do schema do tenant: Project, ProjectMember,
  Document, DocumentVersion, Budget, BudgetItem, Invoice, TimeEntry.

O que NÃO entra:
- O conteúdo binário dos arquivos de `DocumentVersion` (só o nome/caminho
  fica gravado) — backup de arquivo é responsabilidade do storage
  (S3/MinIO), não deste comando.
- A trilha de auditoria (`audit.AuditLogEntry`) — é um log derivado, não
  dado primário; recriar os registros de negócio já gera novas entradas
  de auditoria naturalmente na restauração.

A ordem dos objetos no arquivo importa: é a mesma ordem usada por
`restore_tenant` pra respeitar dependências de FK (Client antes de
Domain/User, Project antes de ProjectMember/Document/Budget, etc.).
"""

import datetime
from pathlib import Path

from django.core import serializers
from django.core.management.base import BaseCommand, CommandError
from django_tenants.utils import schema_context

from erp_saas.apps.budgets.models import Budget, BudgetItem
from erp_saas.apps.documents.models import Document, DocumentVersion
from erp_saas.apps.invoices.models import Invoice
from erp_saas.apps.projects.models import Project, ProjectMember
from erp_saas.apps.tenants.models import Client, Domain
from erp_saas.apps.timesheets.models import TimeEntry
from erp_saas.apps.users.models import User

# Ordem importa: cada model só depois dos que ele referencia via FK.
TENANT_SCHEMA_MODELS = [
    Project,
    ProjectMember,
    Document,
    DocumentVersion,
    Budget,
    BudgetItem,
    Invoice,
    TimeEntry,
]


class Command(BaseCommand):
    help = "Exporta todos os dados de um tenant para um arquivo JSON (ver restore_tenant)."

    def add_arguments(self, parser):
        parser.add_argument("schema_name", help="schema_name do tenant (ex.: acme)")
        parser.add_argument(
            "--output",
            help="Caminho do arquivo de saída (padrão: backup_<schema>_<timestamp>.json)",
        )

    def handle(self, *args, **options):
        schema_name = options["schema_name"]

        with schema_context("public"):
            try:
                tenant = Client.objects.get(schema_name=schema_name)
            except Client.DoesNotExist:
                raise CommandError(f"Nenhum tenant com schema_name='{schema_name}' encontrado.")

            objects = [tenant]
            objects += list(Domain.objects.filter(tenant=tenant))
            objects += list(User.objects.filter(tenant=tenant))

        with schema_context(schema_name):
            for model in TENANT_SCHEMA_MODELS:
                objects += list(model.objects.all())

        data = serializers.serialize("json", objects, indent=2)

        output = options["output"]
        if not output:
            timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
            output = f"backup_{schema_name}_{timestamp}.json"

        path = Path(output)
        path.write_text(data, encoding="utf-8")

        self.stdout.write(
            self.style.SUCCESS(f"Backup de '{schema_name}' salvo em {path} ({len(objects)} registros).")
        )

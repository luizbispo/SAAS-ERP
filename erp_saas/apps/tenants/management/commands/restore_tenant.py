"""Restaura os dados de um tenant a partir de um backup gerado por
`backup_tenant` (ver esse comando pro que exatamente é exportado/omitido).

Uso:
    python manage.py restore_tenant backup_acme_20260805120000.json
    python manage.py restore_tenant backup_acme_20260805120000.json --yes

Escopo: esse comando espera que o tenant (schema) do backup **já exista**
— ele não recria um schema apagado do zero (isso envolveria recriar o
Client, disparar `auto_create_schema` e rodar as migrations de
TENANT_APPS antes de inserir qualquer dado, um caminho bem mais arriscado
que não foi testado aqui). O caso de uso coberto é o mais comum na
prática: recuperar um tenant existente depois de uma perda de dados
(exclusão acidental, bug, migração ruim) — não perda catastrófica do
banco inteiro.
"""

from pathlib import Path

from django.core import serializers
from django.core.management.base import BaseCommand, CommandError
from django_tenants.utils import schema_context

from erp_saas.apps.tenants.models import Client

# Models desses apps vivem no schema público (SHARED_APPS) — todo o resto
# do backup vai pro schema do próprio tenant.
SHARED_APP_LABELS = {"tenants", "users"}


class Command(BaseCommand):
    help = "Restaura os dados de um tenant a partir de um backup do backup_tenant."

    def add_arguments(self, parser):
        parser.add_argument("input_file", help="Arquivo JSON gerado por backup_tenant")
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Não pedir confirmação antes de sobrescrever dados existentes.",
        )

    def handle(self, *args, **options):
        path = Path(options["input_file"])
        if not path.exists():
            raise CommandError(f"Arquivo não encontrado: {path}")

        content = path.read_text(encoding="utf-8")
        deserialized = list(serializers.deserialize("json", content))
        if not deserialized:
            raise CommandError("Backup vazio ou inválido.")

        first = deserialized[0].object
        if not isinstance(first, Client):
            raise CommandError(
                "Formato inesperado: o primeiro registro do backup deveria ser o "
                "Client (tenant) — o arquivo pode não ter sido gerado por backup_tenant."
            )
        schema_name = first.schema_name

        with schema_context("public"):
            if not Client.objects.filter(schema_name=schema_name).exists():
                raise CommandError(
                    f"Tenant '{schema_name}' não existe — restore_tenant não recria um "
                    "schema do zero, só restaura dados num tenant já existente. Crie o "
                    "tenant primeiro (ex.: via /api/signup/) e rode o restore de novo."
                )

        if not options["yes"]:
            confirm = input(
                f"Isso vai sobrescrever os dados atuais do tenant '{schema_name}'. "
                "Digite 'sim' para confirmar: "
            )
            if confirm.strip().lower() != "sim":
                self.stdout.write("Cancelado.")
                return

        restored = 0
        for deserialized_obj in deserialized:
            app_label = deserialized_obj.object._meta.app_label
            context = "public" if app_label in SHARED_APP_LABELS else schema_name
            with schema_context(context):
                deserialized_obj.save()
            restored += 1

        self.stdout.write(
            self.style.SUCCESS(f"Restaurados {restored} registros no tenant '{schema_name}'.")
        )

from django.db import migrations
from django.utils import timezone


PUBLIC_DOMAINS = ["localhost", "127.0.0.1"]


def create_public_tenant(apps, schema_editor):
    Client = apps.get_model("tenants", "Client")
    Domain = apps.get_model("tenants", "Domain")
    connection = schema_editor.connection

    # Ensure we operate on the public schema
    original_schema = connection.schema_name
    try:
        if hasattr(connection, "set_schema_to_public"):
            connection.set_schema_to_public()

        client, _ = Client.objects.get_or_create(
            schema_name="public",
            defaults={
                "name": "Public",
                "paid_until": timezone.now().date(),
                "on_trial": False,
            },
        )

        for host in PUBLIC_DOMAINS:
            Domain.objects.get_or_create(
                domain=host,
                defaults={"tenant": client, "is_primary": host == PUBLIC_DOMAINS[0]},
            )
    finally:
        if hasattr(connection, "set_schema"):
            connection.set_schema(original_schema)


def remove_public_tenant(apps, schema_editor):
    Client = apps.get_model("tenants", "Client")
    Domain = apps.get_model("tenants", "Domain")
    connection = schema_editor.connection

    original_schema = connection.schema_name
    try:
        if hasattr(connection, "set_schema_to_public"):
            connection.set_schema_to_public()

        Domain.objects.filter(domain__in=PUBLIC_DOMAINS).delete()
        Client.objects.filter(schema_name="public").delete()
    finally:
        if hasattr(connection, "set_schema"):
            connection.set_schema(original_schema)


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_public_tenant, remove_public_tenant),
    ]

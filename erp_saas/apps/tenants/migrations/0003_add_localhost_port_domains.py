from django.db import migrations

LOCAL_PORT_DOMAINS = ["localhost:8000", "127.0.0.1:8000"]


def add_port_domains(apps, schema_editor):
    Client = apps.get_model("tenants", "Client")
    Domain = apps.get_model("tenants", "Domain")
    connection = schema_editor.connection

    original_schema = connection.schema_name
    try:
        if hasattr(connection, "set_schema_to_public"):
            connection.set_schema_to_public()

        client = Client.objects.filter(schema_name="public").first()
        if not client:
            return

        for host in LOCAL_PORT_DOMAINS:
            Domain.objects.get_or_create(
                domain=host,
                defaults={"tenant": client, "is_primary": False},
            )
    finally:
        if hasattr(connection, "set_schema"):
            connection.set_schema(original_schema)


def remove_port_domains(apps, schema_editor):
    Domain = apps.get_model("tenants", "Domain")
    connection = schema_editor.connection

    original_schema = connection.schema_name
    try:
        if hasattr(connection, "set_schema_to_public"):
            connection.set_schema_to_public()

        Domain.objects.filter(domain__in=LOCAL_PORT_DOMAINS).delete()
    finally:
        if hasattr(connection, "set_schema"):
            connection.set_schema(original_schema)


class Migration(migrations.Migration):
    dependencies = [
        ("tenants", "0002_create_public_tenant"),
    ]

    operations = [
        migrations.RunPython(add_port_domains, remove_port_domains),
    ]

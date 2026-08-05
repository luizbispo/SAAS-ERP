from django.apps import AppConfig


class AuditConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "erp_saas.apps.audit"
    verbose_name = "Auditoria"

    def ready(self):
        from . import signals  # noqa: F401 - registra os receivers post_save/post_delete

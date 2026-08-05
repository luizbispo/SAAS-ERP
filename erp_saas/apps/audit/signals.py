"""Conecta post_save/post_delete dos models de negócio rastreados à trilha
de auditoria. Registrado em `AuditConfig.ready()` (ver apps.py) — módulo
só tem efeito colateral de conectar os sinais, não expõe nada pra importar.
"""

from django.db.models.fields.files import FieldFile
from django.db.models.signals import post_delete, post_save

from erp_saas.apps.budgets.models import Budget, BudgetItem
from erp_saas.apps.documents.models import Document, DocumentVersion
from erp_saas.apps.invoices.models import Invoice
from erp_saas.apps.projects.models import Project, ProjectMember
from erp_saas.apps.timesheets.models import TimeEntry

from .context import get_current_user
from .models import AuditAction, AuditLogEntry

TRACKED_MODELS = (
    Project,
    ProjectMember,
    Document,
    DocumentVersion,
    Budget,
    BudgetItem,
    Invoice,
    TimeEntry,
)


def _snapshot(instance) -> dict:
    """Estado dos campos concretos do registro no momento da ação.
    FileField vira string (nome/caminho) — nunca serializamos o binário
    aqui, isso é responsabilidade do storage (ver models.py)."""
    data = {}
    for field in instance._meta.fields:
        value = field.value_from_object(instance)
        if isinstance(value, FieldFile):
            value = str(value)
        data[field.name] = value
    return data


def _log(instance, action: str) -> None:
    AuditLogEntry.objects.create(
        app_label=instance._meta.app_label,
        model_name=instance._meta.model_name,
        object_id=str(instance.pk),
        action=action,
        user=get_current_user(),
        snapshot=_snapshot(instance),
    )


def log_save(sender, instance, created, **kwargs):
    _log(instance, AuditAction.CREATED if created else AuditAction.UPDATED)


def log_delete(sender, instance, **kwargs):
    # instance.pk ainda está preenchido aqui — Django só zera depois que o
    # sinal post_delete termina de disparar.
    _log(instance, AuditAction.DELETED)


for _model in TRACKED_MODELS:
    post_save.connect(log_save, sender=_model, dispatch_uid=f"audit_save_{_model._meta.label}")
    post_delete.connect(
        log_delete, sender=_model, dispatch_uid=f"audit_delete_{_model._meta.label}"
    )

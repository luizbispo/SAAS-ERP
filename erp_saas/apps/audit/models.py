from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models


class AuditAction(models.TextChoices):
    CREATED = "CREATED", "Criado"
    UPDATED = "UPDATED", "Atualizado"
    DELETED = "DELETED", "Excluído"


class AuditLogEntry(models.Model):
    """Trilha de auditoria: uma linha por criação/atualização/exclusão de um
    registro de negócio (Project, Document, Budget, Invoice, TimeEntry etc.).

    Vive em TENANT_APPS — cada tenant só enxerga (e só pode) ver a própria
    trilha, isolamento real por schema Postgres, igual aos demais models de
    negócio (ver CLAUDE.md).

    `snapshot` guarda o estado dos campos do registro **no momento da
    ação** (não um diff campo-a-campo) — mais simples de implementar e
    ainda cobre o caso de uso principal ("o que era isso quando X
    aconteceu, e quem fez"). Campos de arquivo (ex.: DocumentVersion.file)
    guardam só o nome/caminho, não o conteúdo binário — backup dos
    arquivos em si é responsabilidade do storage (S3/MinIO), não desta
    trilha.
    """

    app_label = models.CharField(max_length=100)
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=64)
    action = models.CharField(max_length=10, choices=AuditAction.choices)

    # SET_NULL (não CASCADE): se o usuário for excluído depois, a linha de
    # auditoria continua existindo — é justamente o tipo de registro que
    # não deveria desaparecer junto com a conta.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    snapshot = models.JSONField(default=dict, blank=True, encoder=DjangoJSONEncoder)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Registro de auditoria"
        verbose_name_plural = "Registros de auditoria"
        indexes = [
            models.Index(fields=["app_label", "model_name", "object_id"]),
        ]

    def __str__(self) -> str:  # pragma: no cover - representation only
        return f"{self.action} {self.model_name}#{self.object_id}"

from django.conf import settings
from django.db import models

from erp_saas.apps.projects.models import Project


class DocumentCategory(models.TextChoices):
    DRAWING = "DRAWING", "Prancha/Desenho técnico"
    SPECIFICATION = "SPECIFICATION", "Memorial/Especificação"
    CONTRACT = "CONTRACT", "Contrato"
    REPORT = "REPORT", "Relatório"
    OTHER = "OTHER", "Outro"


def document_upload_path(instance, filename):
    """Organiza os arquivos no bucket por projeto/documento/versão.

    Ex.: documents/12/7/v3/planta-baixa.dwg
    """
    version = instance.document_id and instance.version or "tmp"
    return (
        f"documents/{instance.document.project_id}/{instance.document_id}/"
        f"v{version}/{filename}"
    )


class Document(models.Model):
    """Documento "lógico" de um projeto (ex.: "Planta baixa - Pavimento 1").

    O arquivo em si (e seu histórico de revisões) vive em DocumentVersion —
    isso é o que dá o versionamento exigido pelo DMS (plantas, memoriais,
    DWG/RVT/IFC etc. seguem sendo revisados ao longo do projeto).
    """

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="documents")
    title = models.CharField(max_length=200)
    category = models.CharField(
        max_length=20, choices=DocumentCategory.choices, default=DocumentCategory.OTHER
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.title} ({self.project})"

    @property
    def latest_version(self):
        return self.versions.order_by("-version").first()


class DocumentVersion(models.Model):
    """Uma revisão específica do arquivo (versionamento incremental)."""

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="versions")
    version = models.PositiveIntegerField()
    file = models.FileField(upload_to=document_upload_path)
    file_name = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100, blank=True)
    size = models.PositiveBigIntegerField(default=0)
    notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version"]
        constraints = [
            models.UniqueConstraint(
                fields=["document", "version"], name="unique_document_version"
            )
        ]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.document.title} v{self.version}"

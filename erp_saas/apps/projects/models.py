from django.conf import settings
from django.db import models

from erp_saas.apps.users.models import Role


class ProjectStatus(models.TextChoices):
    PLANNING = "PLANNING", "Planejamento"
    IN_PROGRESS = "IN_PROGRESS", "Em andamento"
    ON_HOLD = "ON_HOLD", "Em espera"
    COMPLETED = "COMPLETED", "Concluído"


class Project(models.Model):
    """Projeto de engenharia/arquitetura.

    Este model vive em TENANT_APPS: o isolamento entre escritórios é dado
    pelo próprio schema do Postgres (django-tenants), então não precisa de
    coluna tenant_id — diferente de User, que é uma tabela compartilhada.
    """

    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=ProjectStatus.choices, default=ProjectStatus.PLANNING
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    # Responsável técnico interno pelo projeto (ADMIN/MANAGER/ENGINEER/ARCHITECT).
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_projects",
    )
    # Cliente externo (papel CLIENT) que acompanha este projeto.
    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="client_projects",
        limit_choices_to={"role": Role.CLIENT},
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_projects",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:  # pragma: no cover
        return self.name


class ProjectMember(models.Model):
    """Equipe interna alocada a um projeto (define quem, além de management,
    pode ver/editar o projeto e lançar horas nele)."""

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="project_memberships"
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["project", "user"], name="unique_project_member")
        ]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.user} @ {self.project}"

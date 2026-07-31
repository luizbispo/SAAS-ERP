from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models

from .managers import UserManager


class Role(models.TextChoices):
    """Papéis de usuário dentro de um tenant (escritório).

    Definidos no ERD do projeto (docs/ERD.md):
    ADMIN, MANAGER, ENGINEER, ARCHITECT, CLIENT.
    """

    ADMIN = "ADMIN", "Administrador"
    MANAGER = "MANAGER", "Gerente"
    ENGINEER = "ENGINEER", "Engenheiro(a)"
    ARCHITECT = "ARCHITECT", "Arquiteto(a)"
    CLIENT = "CLIENT", "Cliente"

    @classmethod
    def internal_roles(cls):
        """Papéis de equipe interna do escritório (não-cliente)."""
        return [cls.ADMIN, cls.MANAGER, cls.ENGINEER, cls.ARCHITECT]

    @classmethod
    def management_roles(cls):
        """Papéis com poder de gestão (acesso administrativo ao tenant)."""
        return [cls.ADMIN, cls.MANAGER]


class User(AbstractBaseUser, PermissionsMixin):
    """Usuário da plataforma, associado a um tenant (escritório).

    Importante: este model vive em SHARED_APPS (schema público), não em
    TENANT_APPS. Isso é necessário porque apps compartilhados como
    django.contrib.admin têm FKs para AUTH_USER_MODEL (ex.: LogEntry), e
    essas FKs precisam existir no schema público. Por isso o isolamento
    entre tenants aqui é feito via coluna `tenant_id` (shared schema),
    e não por schema-per-tenant como o restante do sistema.
    """

    tenant = models.ForeignKey(
        "tenants.Client",
        on_delete=models.CASCADE,
        related_name="users",
    )
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.ENGINEER)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(
        default=False,
        help_text="Controla acesso ao Django Admin. Não deve ser confundido com o papel (role).",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "Usuário"
        verbose_name_plural = "Usuários"
        ordering = ["email"]

    def __str__(self) -> str:  # pragma: no cover - representation only
        return self.email

    def get_full_name(self) -> str:
        return self.full_name or self.email

    def get_short_name(self) -> str:
        return self.full_name.split(" ")[0] if self.full_name else self.email

    @property
    def is_management(self) -> bool:
        return self.role in Role.management_roles()

    @property
    def is_client(self) -> bool:
        return self.role == Role.CLIENT

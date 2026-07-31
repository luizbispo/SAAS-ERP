"""Permissões (RBAC) reutilizáveis em qualquer app do projeto.

Uso típico em uma view/viewset:

    class ProjectViewSet(viewsets.ModelViewSet):
        permission_classes = [IsAuthenticated, IsManagementOrReadOnly]

Ou, para restringir a papéis específicos:

    class BudgetViewSet(viewsets.ModelViewSet):
        permission_classes = [IsAuthenticated, HasRole(Role.ADMIN, Role.MANAGER)]
"""

from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import Role


class IsAdmin(BasePermission):
    """Permite acesso apenas a usuários com papel ADMIN."""

    message = "Apenas administradores podem realizar esta ação."

    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == Role.ADMIN
        )


class IsManagement(BasePermission):
    """Permite acesso a ADMIN e MANAGER (papéis de gestão)."""

    message = "Apenas administradores ou gerentes podem realizar esta ação."

    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_management
        )


class IsInternalStaff(BasePermission):
    """Permite acesso a qualquer papel interno do escritório (não-cliente)."""

    message = "Esta ação é restrita à equipe do escritório."

    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and not request.user.is_client
        )


class IsManagementOrReadOnly(BasePermission):
    """Qualquer usuário autenticado pode ler; só ADMIN/MANAGER pode escrever."""

    def has_permission(self, request, view) -> bool:
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_management


class IsSelfOrManagement(BasePermission):
    """Permite que o usuário edite seus próprios dados, ou ADMIN/MANAGER edite qualquer um."""

    def has_object_permission(self, request, view, obj) -> bool:
        if request.user.is_management:
            return True
        return obj == request.user


def HasRole(*roles):
    """Fábrica de permission class: libera acesso apenas aos papéis informados.

    Exemplo: permission_classes = [IsAuthenticated, HasRole(Role.ENGINEER, Role.ARCHITECT)]
    """

    class _HasRole(BasePermission):
        message = f"Ação restrita aos papéis: {', '.join(roles)}."

        def has_permission(self, request, view) -> bool:
            return bool(
                request.user
                and request.user.is_authenticated
                and request.user.role in roles
            )

    return _HasRole

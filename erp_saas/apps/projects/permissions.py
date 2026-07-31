from rest_framework.permissions import SAFE_METHODS, BasePermission


def can_view_project(user, project) -> bool:
    """Regra de visibilidade de projeto, reaproveitada por outros apps
    (Document, Budget, Invoice, TimeEntry) cujo acesso deriva do projeto."""
    if user.is_management:
        return True
    if user.is_client:
        return project.client_id == user.id
    return project.members.filter(user_id=user.id).exists()


def can_edit_project(user, project) -> bool:
    """Regra de edição de projeto. Clientes nunca editam."""
    if user.is_management:
        return True
    if user.is_client:
        return False
    return project.members.filter(user_id=user.id).exists()


class ProjectAccessPermission(BasePermission):
    """RBAC de objeto para Project.

    - ADMIN/MANAGER: acesso total (ver e editar qualquer projeto do tenant).
    - Equipe interna (ENGINEER/ARCHITECT) alocada como membro: pode ver e
      editar o projeto em que está alocada.
    - CLIENT: pode apenas visualizar (somente leitura) o(s) projeto(s) em
      que é o cliente vinculado.
    """

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in SAFE_METHODS:
            return can_view_project(request.user, obj)
        return can_edit_project(request.user, obj)

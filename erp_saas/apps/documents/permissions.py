from rest_framework.permissions import SAFE_METHODS, BasePermission

from erp_saas.apps.projects.permissions import can_edit_project, can_view_project


class DocumentAccessPermission(BasePermission):
    """Acesso a Document herda diretamente as regras do Project pai:
    quem pode ver/editar o projeto pode ver/editar seus documentos.
    Exclusão de documentos, porém, é restrita a ADMIN/MANAGER.
    """

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        project = obj.project

        if request.method in SAFE_METHODS:
            return can_view_project(user, project)

        if request.method == "DELETE":
            return user.is_management

        return can_edit_project(user, project)


class DocumentVersionAccessPermission(BasePermission):
    """Mesma regra de Document, aplicada via obj.document.project."""

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        project = obj.document.project

        if request.method in SAFE_METHODS:
            return can_view_project(user, project)
        if request.method == "DELETE":
            return user.is_management
        return can_edit_project(user, project)

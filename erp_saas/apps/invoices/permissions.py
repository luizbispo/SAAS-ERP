from rest_framework.permissions import SAFE_METHODS, BasePermission

from erp_saas.apps.projects.permissions import can_view_project


class InvoiceAccessPermission(BasePermission):
    """Visibilidade herdada do projeto (inclui o cliente — ele precisa ver
    suas próprias faturas). Escrita é restrita à gestão (ADMIN/MANAGER):
    faturamento é decisão financeira, não de execução do projeto."""

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        project = obj.budget.project
        if request.method in SAFE_METHODS:
            return can_view_project(request.user, project)
        return request.user.is_management

from rest_framework.permissions import SAFE_METHODS, BasePermission

from erp_saas.apps.projects.permissions import can_view_project


class TimeEntryAccessPermission(BasePermission):
    """Timesheet é dado de custo interno do escritório.

    - CLIENT: nunca tem acesso (nem leitura) — regra diferente de
      Document/Budget, que o cliente pode ver.
    - ADMIN/MANAGER: veem e editam todos os apontamentos do projeto.
    - Equipe interna alocada no projeto: vê e edita **apenas os próprios**
      apontamentos.
    """

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and not user.is_client)

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if user.is_client:
            return False
        if user.is_management:
            return can_view_project(user, obj.project)
        # Equipe interna: só o próprio apontamento, e só se ainda tiver
        # acesso ao projeto.
        return obj.user_id == user.id and can_view_project(user, obj.project)

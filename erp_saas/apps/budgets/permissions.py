from rest_framework.permissions import SAFE_METHODS, BasePermission

from erp_saas.apps.projects.permissions import can_view_project


class BudgetAccessPermission(BasePermission):
    """Visibilidade herdada do projeto. Escrita (criar/editar itens) é
    restrita à equipe interna com acesso ao projeto — clientes nunca
    editam um orçamento, apenas o visualizam e o aprovam/rejeitam (ver
    BudgetViewSet.approve/reject)."""

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        # approve/reject têm sua própria checagem de autorização (o cliente
        # pode decidir o orçamento, mesmo não podendo editá-lo) — ver
        # BudgetViewSet._decide.
        if getattr(view, "action", None) in ("approve", "reject"):
            return True

        project = obj.project
        user = request.user

        if request.method in SAFE_METHODS:
            return can_view_project(user, project)

        # Escrita "normal" (edição de valores/itens): só equipe interna,
        # nunca o cliente, e só enquanto o orçamento ainda é um rascunho.
        if user.is_client:
            return False
        return can_view_project(user, project) and obj.status == "DRAFT"

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from erp_saas.apps.projects.models import Project
from erp_saas.apps.projects.permissions import can_edit_project, can_view_project

from .models import Budget, BudgetItem, BudgetStatus
from .permissions import BudgetAccessPermission
from .serializers import BudgetItemSerializer, BudgetSerializer


class BudgetViewSet(viewsets.ModelViewSet):
    """Orçamentos de um projeto (aninhado em /projects/{project_pk}/budgets/).

    Fluxo: equipe interna cria e edita em DRAFT; o cliente do projeto
    aprova ou rejeita via as actions /approve e /reject (só funcionam
    enquanto o orçamento está em DRAFT).
    """

    serializer_class = BudgetSerializer
    permission_classes = [permissions.IsAuthenticated, BudgetAccessPermission]

    def _get_project(self):
        return get_object_or_404(Project, pk=self.kwargs["project_pk"])

    def get_queryset(self):
        project = self._get_project()
        if not can_view_project(self.request.user, project):
            raise PermissionDenied("Você não tem acesso a este projeto.")
        return Budget.objects.filter(project=project).prefetch_related("items")

    def perform_create(self, serializer):
        project = self._get_project()
        user = self.request.user
        if user.is_client or not can_edit_project(user, project):
            raise PermissionDenied("Você não pode criar orçamentos para este projeto.")
        serializer.save(project=project, created_by=user)

    def _decide(self, request, pk, new_status):
        budget = self.get_object()
        user = request.user

        if budget.status != BudgetStatus.DRAFT:
            return Response(
                {"detail": "Este orçamento já foi decidido e não pode ser alterado."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        is_the_client = user.is_client and budget.project.client_id == user.id
        if not (is_the_client or user.is_management):
            raise PermissionDenied(
                "Apenas o cliente do projeto (ou a gestão) pode aprovar/rejeitar o orçamento."
            )

        budget.status = new_status
        budget.decided_by = user
        budget.decided_at = timezone.now()
        budget.save(update_fields=["status", "decided_by", "decided_at", "updated_at"])
        return Response(BudgetSerializer(budget).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None, project_pk=None):
        return self._decide(request, pk, BudgetStatus.APPROVED)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None, project_pk=None):
        return self._decide(request, pk, BudgetStatus.REJECTED)


class BudgetItemViewSet(viewsets.ModelViewSet):
    """Itens/linhas de um orçamento (aninhado em /budgets/{budget_pk}/items/).

    Só pode ser alterado enquanto o orçamento estiver em DRAFT, e nunca
    pelo cliente — apenas pela equipe interna com acesso ao projeto.
    """

    serializer_class = BudgetItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _get_budget(self):
        return get_object_or_404(Budget, pk=self.kwargs["budget_pk"])

    def _check_can_edit(self, budget):
        user = self.request.user
        if user.is_client or not can_edit_project(user, budget.project):
            raise PermissionDenied("Você não pode alterar itens deste orçamento.")
        if budget.status != BudgetStatus.DRAFT:
            raise PermissionDenied("Este orçamento já foi decidido e não pode mais ser editado.")

    def get_queryset(self):
        budget = self._get_budget()
        if not can_view_project(self.request.user, budget.project):
            raise PermissionDenied("Você não tem acesso a este orçamento.")
        return BudgetItem.objects.filter(budget=budget)

    def perform_create(self, serializer):
        budget = self._get_budget()
        self._check_can_edit(budget)
        serializer.save(budget=budget)
        budget.recalculate_total()

    def perform_update(self, serializer):
        budget = self._get_budget()
        self._check_can_edit(budget)
        serializer.save()
        budget.recalculate_total()

    def perform_destroy(self, instance):
        budget = self._get_budget()
        self._check_can_edit(budget)
        instance.delete()
        budget.recalculate_total()

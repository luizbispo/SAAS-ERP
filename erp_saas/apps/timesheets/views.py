from django.shortcuts import get_object_or_404
from django.db.models import Sum
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from erp_saas.apps.projects.models import Project
from erp_saas.apps.projects.permissions import can_edit_project, can_view_project

from .models import TimeEntry
from .permissions import TimeEntryAccessPermission
from .serializers import TimeEntrySerializer


class TimeEntryViewSet(viewsets.ModelViewSet):
    """Apontamentos de horas (aninhado em /projects/{project_pk}/timesheets/).

    Visibilidade: gestão vê tudo; equipe interna vê só os próprios
    apontamentos; cliente não tem acesso (dado de custo interno).
    """

    serializer_class = TimeEntrySerializer
    permission_classes = [permissions.IsAuthenticated, TimeEntryAccessPermission]

    def _get_project(self):
        return get_object_or_404(Project, pk=self.kwargs["project_pk"])

    def get_queryset(self):
        project = self._get_project()
        user = self.request.user

        if user.is_client or not can_view_project(user, project):
            raise PermissionDenied("Você não tem acesso aos apontamentos deste projeto.")

        qs = TimeEntry.objects.filter(project=project).select_related("user")
        if user.is_management:
            return qs
        return qs.filter(user=user)

    def perform_create(self, serializer):
        project = self._get_project()
        user = self.request.user
        target_user = serializer.validated_data.get("user", user)

        if not user.is_management and target_user != user:
            raise PermissionDenied("Você só pode lançar horas para si mesmo.")
        if not can_edit_project(target_user, project) and not user.is_management:
            raise PermissionDenied("Você precisa estar alocado neste projeto para lançar horas.")

        serializer.save(project=project, user=target_user)

    @action(detail=False, methods=["get"])
    def summary(self, request, project_pk=None):
        """Total de horas por usuário no projeto (visão de custo/gestão).

        Equipe interna recebe só o próprio total; gestão vê o total de
        todo mundo.
        """
        queryset = self.get_queryset()
        totals = (
            queryset.values("user_id", "user__email")
            .annotate(total_hours=Sum("hours"))
            .order_by("-total_hours")
        )
        return Response(list(totals))

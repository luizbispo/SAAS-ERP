from rest_framework import permissions, viewsets
from rest_framework.exceptions import PermissionDenied

from erp_saas.apps.users.permissions import IsManagement

from .models import Project, ProjectMember
from .permissions import ProjectAccessPermission
from .serializers import ProjectListSerializer, ProjectMemberSerializer, ProjectSerializer


class ProjectViewSet(viewsets.ModelViewSet):
    """CRUD de projetos, com visibilidade dependente do papel do usuário:

    - ADMIN/MANAGER: veem todos os projetos do tenant.
    - Equipe interna (ENGINEER/ARCHITECT): veem só os projetos em que estão
      alocados como membro.
    - CLIENT: vê só o(s) projeto(s) em que é o cliente vinculado.
    """

    permission_classes = [permissions.IsAuthenticated, ProjectAccessPermission]

    def get_serializer_class(self):
        if self.action == "list":
            return ProjectListSerializer
        return ProjectSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Project.objects.select_related("manager", "client").prefetch_related("members")

        if user.is_management:
            return qs
        if user.is_client:
            return qs.filter(client=user)
        return qs.filter(members__user=user).distinct()

    def perform_create(self, serializer):
        if not self.request.user.is_management:
            raise PermissionDenied("Apenas administradores ou gerentes criam projetos.")
        serializer.save()


class ProjectMemberViewSet(viewsets.ModelViewSet):
    """Gestão da equipe alocada a um projeto — restrito a ADMIN/MANAGER."""

    serializer_class = ProjectMemberSerializer
    permission_classes = [permissions.IsAuthenticated, IsManagement]

    def get_queryset(self):
        return ProjectMember.objects.filter(project_id=self.kwargs["project_pk"])

    def perform_create(self, serializer):
        project = Project.objects.filter(pk=self.kwargs["project_pk"]).first()
        if project is None:
            raise PermissionDenied("Projeto não encontrado.")
        serializer.save(project=project)

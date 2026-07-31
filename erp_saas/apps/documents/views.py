from django.shortcuts import get_object_or_404
from rest_framework import permissions, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, MultiPartParser

from erp_saas.apps.projects.models import Project
from erp_saas.apps.projects.permissions import can_edit_project, can_view_project

from .models import Document, DocumentVersion
from .permissions import DocumentAccessPermission, DocumentVersionAccessPermission
from .serializers import DocumentSerializer, DocumentVersionSerializer


class DocumentViewSet(viewsets.ModelViewSet):
    """Documentos de um projeto (aninhado em /projects/{project_pk}/documents/).

    A visibilidade é 100% herdada do projeto pai: quem pode ver o projeto
    vê seus documentos; quem pode editar o projeto pode criar documentos.
    """

    serializer_class = DocumentSerializer
    permission_classes = [permissions.IsAuthenticated, DocumentAccessPermission]

    def _get_project(self):
        return get_object_or_404(Project, pk=self.kwargs["project_pk"])

    def get_queryset(self):
        project = self._get_project()
        if not can_view_project(self.request.user, project):
            raise PermissionDenied("Você não tem acesso a este projeto.")
        return Document.objects.filter(project=project).select_related("created_by")

    def perform_create(self, serializer):
        project = self._get_project()
        if not can_edit_project(self.request.user, project):
            raise PermissionDenied("Você não pode adicionar documentos a este projeto.")
        serializer.save(project=project, created_by=self.request.user)


class DocumentVersionViewSet(viewsets.ModelViewSet):
    """Revisões de um documento (aninhado em /documents/{document_pk}/versions/).

    Toda revisão nova recebe automaticamente o próximo número de versão —
    versões antigas nunca são sobrescritas, ficam no histórico.
    """

    serializer_class = DocumentVersionSerializer
    permission_classes = [permissions.IsAuthenticated, DocumentVersionAccessPermission]
    parser_classes = [MultiPartParser, FormParser]

    def _get_document(self):
        return get_object_or_404(Document, pk=self.kwargs["document_pk"])

    def get_queryset(self):
        document = self._get_document()
        if not can_view_project(self.request.user, document.project):
            raise PermissionDenied("Você não tem acesso a este documento.")
        return DocumentVersion.objects.filter(document=document).select_related("uploaded_by")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["document"] = self._get_document()
        return context

    def perform_create(self, serializer):
        document = self._get_document()
        if not can_edit_project(self.request.user, document.project):
            raise PermissionDenied("Você não pode enviar uma nova versão para este documento.")
        serializer.save()  # a lógica de criação usa context["document"] (ver serializer)

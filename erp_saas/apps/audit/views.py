from rest_framework import permissions, viewsets

from erp_saas.apps.users.permissions import IsManagement

from .models import AuditLogEntry
from .serializers import AuditLogEntrySerializer


class AuditLogEntryViewSet(viewsets.ReadOnlyModelViewSet):
    """Consulta da trilha de auditoria — só leitura, restrita a ADMIN/MANAGER.

    Filtros opcionais via query string: ?app_label=projects&model_name=project
    &object_id=5 — úteis pra ver o histórico de um registro específico
    (ex.: "tudo que aconteceu com o Projeto #5").
    """

    serializer_class = AuditLogEntrySerializer
    permission_classes = [permissions.IsAuthenticated, IsManagement]

    def get_queryset(self):
        queryset = AuditLogEntry.objects.select_related("user")
        params = self.request.query_params
        for field in ("app_label", "model_name", "object_id", "action"):
            value = params.get(field)
            if value:
                queryset = queryset.filter(**{field: value})
        return queryset

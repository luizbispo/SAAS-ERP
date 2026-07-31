from django.urls import path

from .views import DocumentVersionViewSet, DocumentViewSet

document_list = DocumentViewSet.as_view({"get": "list", "post": "create"})
document_detail = DocumentViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)
version_list = DocumentVersionViewSet.as_view({"get": "list", "post": "create"})
version_detail = DocumentVersionViewSet.as_view(
    {"get": "retrieve", "delete": "destroy"}
)

urlpatterns = [
    path(
        "projects/<int:project_pk>/documents/",
        document_list,
        name="project-documents-list",
    ),
    path(
        "projects/<int:project_pk>/documents/<int:pk>/",
        document_detail,
        name="project-documents-detail",
    ),
    path(
        "documents/<int:document_pk>/versions/",
        version_list,
        name="document-versions-list",
    ),
    path(
        "documents/<int:document_pk>/versions/<int:pk>/",
        version_detail,
        name="document-versions-detail",
    ),
]

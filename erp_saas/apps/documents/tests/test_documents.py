from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status

from erp_saas.apps.projects.models import Project, ProjectMember
from erp_saas.apps.users.models import Role
from erp_saas.testing import TenantAPITestCase


class DocumentVersioningTests(TenantAPITestCase):
    def setUp(self):
        self.admin = self.make_user("admin@acme.com", role=Role.ADMIN)
        self.engineer = self.make_user("eng@acme.com", role=Role.ENGINEER)
        self.client_user = self.make_user("client@empresa.com", role=Role.CLIENT)

        self.project = Project.objects.create(
            name="Edifício Central", created_by=self.admin, client=self.client_user
        )
        ProjectMember.objects.create(project=self.project, user=self.engineer)

    def _create_document(self, user):
        return self.api_client(user).post(
            f"/api/projects/{self.project.id}/documents/",
            {"title": "Planta Baixa", "category": "DRAWING"},
            format="json",
        )

    def _upload_version(self, user, document_id, content=b"conteudo v1", notes=""):
        upload = SimpleUploadedFile("planta.txt", content, content_type="text/plain")
        return self.api_client(user).post(
            f"/api/documents/{document_id}/versions/",
            {"file": upload, "notes": notes},
            format="multipart",
        )

    def test_project_member_can_create_document_and_upload_versions(self):
        doc_response = self._create_document(self.engineer)
        assert doc_response.status_code == status.HTTP_201_CREATED
        document_id = doc_response.data["id"]

        v1 = self._upload_version(self.engineer, document_id, b"revisao 1", notes="Primeira")
        assert v1.status_code == status.HTTP_201_CREATED
        assert v1.data["version"] == 1

        v2 = self._upload_version(self.engineer, document_id, b"revisao 2", notes="Correções")
        assert v2.status_code == status.HTTP_201_CREATED
        assert v2.data["version"] == 2

        detail = self.api_client(self.engineer).get(
            f"/api/projects/{self.project.id}/documents/{document_id}/"
        )
        assert detail.data["latest_version"]["version"] == 2
        assert detail.data["versions_count"] == 2

    def test_client_can_view_but_not_upload(self):
        document_id = self._create_document(self.engineer).data["id"]
        self._upload_version(self.engineer, document_id)

        listing = self.api_client(self.client_user).get(
            f"/api/projects/{self.project.id}/documents/"
        )
        assert listing.status_code == status.HTTP_200_OK
        assert len(listing.data) == 1

        blocked_upload = self._upload_version(self.client_user, document_id)
        assert blocked_upload.status_code == status.HTTP_403_FORBIDDEN

        blocked_create = self._create_document(self.client_user)
        assert blocked_create.status_code == status.HTTP_403_FORBIDDEN

    def test_engineer_without_project_access_is_blocked(self):
        outsider = self.make_user("outsider@acme.com", role=Role.ENGINEER)
        response = self.api_client(outsider).get(f"/api/projects/{self.project.id}/documents/")
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_only_management_can_delete_document(self):
        document_id = self._create_document(self.engineer).data["id"]

        denied = self.api_client(self.engineer).delete(
            f"/api/projects/{self.project.id}/documents/{document_id}/"
        )
        assert denied.status_code == status.HTTP_403_FORBIDDEN

        allowed = self.api_client(self.admin).delete(
            f"/api/projects/{self.project.id}/documents/{document_id}/"
        )
        assert allowed.status_code == status.HTTP_204_NO_CONTENT

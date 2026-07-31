from rest_framework import status

from erp_saas.apps.projects.models import Project, ProjectMember
from erp_saas.apps.users.models import Role
from erp_saas.testing import TenantAPITestCase


class ProjectVisibilityTests(TenantAPITestCase):
    def setUp(self):
        self.admin = self.make_user("admin@acme.com", role=Role.ADMIN)
        self.engineer = self.make_user("eng@acme.com", role=Role.ENGINEER)
        self.other_engineer = self.make_user("other@acme.com", role=Role.ENGINEER)
        self.client_user = self.make_user("client@empresa.com", role=Role.CLIENT)

        self.project = Project.objects.create(name="Edifício Central", created_by=self.admin)
        self.other_project = Project.objects.create(name="Outro Projeto", created_by=self.admin)
        ProjectMember.objects.create(project=self.project, user=self.engineer)

    def test_management_sees_all_projects(self):
        response = self.api_client(self.admin).get("/api/projects/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2

    def test_engineer_sees_only_projects_where_member(self):
        response = self.api_client(self.engineer).get("/api/projects/")
        assert response.status_code == status.HTTP_200_OK
        assert [p["id"] for p in response.data] == [self.project.id]

    def test_engineer_not_member_of_any_project_sees_nothing(self):
        response = self.api_client(self.other_engineer).get("/api/projects/")
        assert response.status_code == status.HTTP_200_OK
        assert response.data == []

    def test_client_sees_only_own_linked_project(self):
        self.project.client = self.client_user
        self.project.save(update_fields=["client"])

        response = self.api_client(self.client_user).get("/api/projects/")
        assert response.status_code == status.HTTP_200_OK
        assert [p["id"] for p in response.data] == [self.project.id]

    def test_engineer_cannot_create_project(self):
        response = self.api_client(self.engineer).post(
            "/api/projects/", {"name": "Projeto Indevido"}, format="json"
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_admin_can_create_project(self):
        response = self.api_client(self.admin).post(
            "/api/projects/", {"name": "Projeto Novo"}, format="json"
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["created_by"] == self.admin.id

    def test_only_management_can_add_project_members(self):
        response = self.api_client(self.engineer).post(
            f"/api/projects/{self.project.id}/members/",
            {"user": self.other_engineer.id},
            format="json",
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

        response = self.api_client(self.admin).post(
            f"/api/projects/{self.project.id}/members/",
            {"user": self.other_engineer.id},
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED

    def test_becoming_member_grants_visibility(self):
        assert self.api_client(self.other_engineer).get("/api/projects/").data == []

        ProjectMember.objects.create(project=self.project, user=self.other_engineer)

        response = self.api_client(self.other_engineer).get("/api/projects/")
        assert [p["id"] for p in response.data] == [self.project.id]

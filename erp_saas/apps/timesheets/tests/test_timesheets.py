from decimal import Decimal

from rest_framework import status

from erp_saas.apps.projects.models import Project, ProjectMember
from erp_saas.apps.users.models import Role
from erp_saas.testing import TenantAPITestCase


class TimesheetRBACTests(TenantAPITestCase):
    def setUp(self):
        self.admin = self.make_user("admin@acme.com", role=Role.ADMIN)
        self.maria = self.make_user("maria@acme.com", role=Role.ENGINEER)
        self.client_user = self.make_user("client@empresa.com", role=Role.CLIENT)

        self.project = Project.objects.create(
            name="Edifício Central", created_by=self.admin, client=self.client_user
        )
        ProjectMember.objects.create(project=self.project, user=self.maria)

    def _log_hours(self, user, hours="8.00", target_user=None):
        payload = {"date": "2026-07-30", "hours": hours, "description": "Trabalho"}
        if target_user is not None:
            payload["user"] = target_user.id
        return self.api_client(user).post(
            f"/api/projects/{self.project.id}/timesheets/", payload, format="json"
        )

    def test_user_logs_own_hours_without_specifying_user(self):
        response = self._log_hours(self.maria)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["user"] == self.maria.id

    def test_user_cannot_log_hours_for_someone_else(self):
        response = self._log_hours(self.maria, target_user=self.admin)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_management_can_log_hours_for_someone_else(self):
        response = self._log_hours(self.admin, target_user=self.maria)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["user"] == self.maria.id

    def test_engineer_sees_only_own_entries(self):
        self._log_hours(self.maria)
        self._log_hours(self.admin)

        response = self.api_client(self.maria).get(f"/api/projects/{self.project.id}/timesheets/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]["user"] == self.maria.id

    def test_management_sees_all_entries(self):
        self._log_hours(self.maria)
        self._log_hours(self.admin)

        response = self.api_client(self.admin).get(f"/api/projects/{self.project.id}/timesheets/")
        assert len(response.data) == 2

    def test_client_is_completely_blocked(self):
        response = self.api_client(self.client_user).get(
            f"/api/projects/{self.project.id}/timesheets/"
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_summary_aggregates_hours_per_user(self):
        self._log_hours(self.maria, hours="8.00")
        self._log_hours(self.admin, hours="4.00")

        response = self.api_client(self.admin).get(
            f"/api/projects/{self.project.id}/timesheets/summary/"
        )
        assert response.status_code == status.HTTP_200_OK
        totals = {row["user__email"]: Decimal(str(row["total_hours"])) for row in response.data}
        assert totals["maria@acme.com"] == Decimal("8.00")
        assert totals["admin@acme.com"] == Decimal("4.00")

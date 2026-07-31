from decimal import Decimal

from rest_framework import status

from erp_saas.apps.budgets.models import Budget, BudgetStatus
from erp_saas.apps.projects.models import Project, ProjectMember
from erp_saas.apps.users.models import Role
from erp_saas.testing import TenantAPITestCase


class BudgetFlowTests(TenantAPITestCase):
    def setUp(self):
        self.admin = self.make_user("admin@acme.com", role=Role.ADMIN)
        self.engineer = self.make_user("eng@acme.com", role=Role.ENGINEER)
        self.client_user = self.make_user("client@empresa.com", role=Role.CLIENT)

        self.project = Project.objects.create(
            name="Edifício Central", created_by=self.admin, client=self.client_user
        )
        ProjectMember.objects.create(project=self.project, user=self.engineer)

    def _create_budget(self, user=None):
        user = user or self.engineer
        return self.api_client(user).post(
            f"/api/projects/{self.project.id}/budgets/", {"title": "Orçamento"}, format="json"
        )

    def _add_item(self, budget_id, quantity, unit_price, user=None):
        user = user or self.engineer
        return self.api_client(user).post(
            f"/api/budgets/{budget_id}/items/",
            {"description": "Item", "quantity": quantity, "unit_price": unit_price},
            format="json",
        )

    def test_total_amount_recalculates_as_items_change(self):
        budget_id = self._create_budget().data["id"]
        self._add_item(budget_id, "40.00", "150.00")
        self._add_item(budget_id, "1.00", "12000.00")

        budget = Budget.objects.get(pk=budget_id)
        assert budget.total_amount == Decimal("18000.00")

    def test_client_cannot_add_items(self):
        budget_id = self._create_budget().data["id"]
        response = self._add_item(budget_id, "1", "1", user=self.client_user)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_client_approves_and_locks_editing(self):
        budget_id = self._create_budget().data["id"]
        self._add_item(budget_id, "1", "100.00")

        approve = self.api_client(self.client_user).post(
            f"/api/projects/{self.project.id}/budgets/{budget_id}/approve/"
        )
        assert approve.status_code == status.HTTP_200_OK
        assert approve.data["status"] == BudgetStatus.APPROVED

        blocked = self._add_item(budget_id, "1", "1", user=self.admin)
        assert blocked.status_code == status.HTTP_403_FORBIDDEN

    def test_client_rejects_budget(self):
        budget_id = self._create_budget().data["id"]
        reject = self.api_client(self.client_user).post(
            f"/api/projects/{self.project.id}/budgets/{budget_id}/reject/"
        )
        assert reject.status_code == status.HTTP_200_OK
        assert reject.data["status"] == BudgetStatus.REJECTED

    def test_engineer_not_the_client_cannot_approve(self):
        budget_id = self._create_budget().data["id"]
        response = self.api_client(self.engineer).post(
            f"/api/projects/{self.project.id}/budgets/{budget_id}/approve/"
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_cannot_decide_budget_twice(self):
        budget_id = self._create_budget().data["id"]
        self.api_client(self.client_user).post(
            f"/api/projects/{self.project.id}/budgets/{budget_id}/approve/"
        )
        second = self.api_client(self.client_user).post(
            f"/api/projects/{self.project.id}/budgets/{budget_id}/reject/"
        )
        assert second.status_code == status.HTTP_400_BAD_REQUEST

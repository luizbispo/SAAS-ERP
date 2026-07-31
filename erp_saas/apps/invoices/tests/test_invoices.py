from decimal import Decimal

from rest_framework import status

from erp_saas.apps.budgets.models import Budget, BudgetItem, BudgetStatus
from erp_saas.apps.invoices.models import InvoiceStatus
from erp_saas.apps.projects.models import Project, ProjectMember
from erp_saas.apps.users.models import Role
from erp_saas.testing import TenantAPITestCase


class InvoiceFlowTests(TenantAPITestCase):
    def setUp(self):
        self.admin = self.make_user("admin@acme.com", role=Role.ADMIN)
        self.engineer = self.make_user("eng@acme.com", role=Role.ENGINEER)
        self.client_user = self.make_user("client@empresa.com", role=Role.CLIENT)

        self.project = Project.objects.create(
            name="Edifício Central", created_by=self.admin, client=self.client_user
        )
        ProjectMember.objects.create(project=self.project, user=self.engineer)

        self.budget = Budget.objects.create(project=self.project, created_by=self.admin)
        BudgetItem.objects.create(budget=self.budget, description="Item", unit_price=Decimal("500.00"))
        self.budget.recalculate_total()

    def test_cannot_generate_invoice_from_draft_budget(self):
        response = self.api_client(self.admin).post(
            f"/api/budgets/{self.budget.id}/invoices/",
            {"issue_date": "2026-08-01", "due_date": "2026-08-30"},
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_engineer_cannot_generate_invoice_even_if_approved(self):
        self.budget.status = BudgetStatus.APPROVED
        self.budget.save(update_fields=["status"])

        response = self.api_client(self.engineer).post(
            f"/api/budgets/{self.budget.id}/invoices/",
            {"issue_date": "2026-08-01", "due_date": "2026-08-30"},
            format="json",
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_admin_generates_invoice_with_amount_from_budget(self):
        self.budget.status = BudgetStatus.APPROVED
        self.budget.save(update_fields=["status"])

        response = self.api_client(self.admin).post(
            f"/api/budgets/{self.budget.id}/invoices/",
            {"issue_date": "2026-08-01", "due_date": "2026-08-30"},
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert Decimal(response.data["amount"]) == Decimal("500.00")
        assert response.data["status"] == InvoiceStatus.PENDING

    def test_client_sees_invoice_but_cannot_mark_paid_or_cancel(self):
        self.budget.status = BudgetStatus.APPROVED
        self.budget.save(update_fields=["status"])
        invoice_id = self.api_client(self.admin).post(
            f"/api/budgets/{self.budget.id}/invoices/",
            {"issue_date": "2026-08-01", "due_date": "2026-08-30"},
            format="json",
        ).data["id"]

        listing = self.api_client(self.client_user).get(f"/api/budgets/{self.budget.id}/invoices/")
        assert listing.status_code == status.HTTP_200_OK
        assert len(listing.data) == 1

        blocked = self.api_client(self.client_user).post(
            f"/api/budgets/{self.budget.id}/invoices/{invoice_id}/mark-paid/"
        )
        assert blocked.status_code == status.HTTP_403_FORBIDDEN

    def test_admin_marks_invoice_as_paid(self):
        self.budget.status = BudgetStatus.APPROVED
        self.budget.save(update_fields=["status"])
        invoice_id = self.api_client(self.admin).post(
            f"/api/budgets/{self.budget.id}/invoices/",
            {"issue_date": "2026-08-01", "due_date": "2026-08-30"},
            format="json",
        ).data["id"]

        response = self.api_client(self.admin).post(
            f"/api/budgets/{self.budget.id}/invoices/{invoice_id}/mark-paid/"
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data["status"] == InvoiceStatus.PAID

    def test_cannot_cancel_a_paid_invoice(self):
        self.budget.status = BudgetStatus.APPROVED
        self.budget.save(update_fields=["status"])
        invoice_id = self.api_client(self.admin).post(
            f"/api/budgets/{self.budget.id}/invoices/",
            {"issue_date": "2026-08-01", "due_date": "2026-08-30"},
            format="json",
        ).data["id"]
        self.api_client(self.admin).post(f"/api/budgets/{self.budget.id}/invoices/{invoice_id}/mark-paid/")

        response = self.api_client(self.admin).post(
            f"/api/budgets/{self.budget.id}/invoices/{invoice_id}/cancel/"
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

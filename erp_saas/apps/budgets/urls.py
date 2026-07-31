from django.urls import path

from .views import BudgetItemViewSet, BudgetViewSet

budget_list = BudgetViewSet.as_view({"get": "list", "post": "create"})
budget_detail = BudgetViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)
budget_approve = BudgetViewSet.as_view({"post": "approve"})
budget_reject = BudgetViewSet.as_view({"post": "reject"})

item_list = BudgetItemViewSet.as_view({"get": "list", "post": "create"})
item_detail = BudgetItemViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)

urlpatterns = [
    path("projects/<int:project_pk>/budgets/", budget_list, name="project-budgets-list"),
    path(
        "projects/<int:project_pk>/budgets/<int:pk>/",
        budget_detail,
        name="project-budgets-detail",
    ),
    path(
        "projects/<int:project_pk>/budgets/<int:pk>/approve/",
        budget_approve,
        name="project-budgets-approve",
    ),
    path(
        "projects/<int:project_pk>/budgets/<int:pk>/reject/",
        budget_reject,
        name="project-budgets-reject",
    ),
    path("budgets/<int:budget_pk>/items/", item_list, name="budget-items-list"),
    path("budgets/<int:budget_pk>/items/<int:pk>/", item_detail, name="budget-items-detail"),
]

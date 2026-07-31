from django.urls import path

from .views import TimeEntryViewSet

list_view = TimeEntryViewSet.as_view({"get": "list", "post": "create"})
detail_view = TimeEntryViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)
summary_view = TimeEntryViewSet.as_view({"get": "summary"})

urlpatterns = [
    path("projects/<int:project_pk>/timesheets/", list_view, name="project-timesheets-list"),
    path(
        "projects/<int:project_pk>/timesheets/summary/",
        summary_view,
        name="project-timesheets-summary",
    ),
    path(
        "projects/<int:project_pk>/timesheets/<int:pk>/",
        detail_view,
        name="project-timesheets-detail",
    ),
]

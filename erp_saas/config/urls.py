from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("erp_saas.apps.users.urls")),
    path("api/", include("erp_saas.apps.projects.urls")),
    path("api/", include("erp_saas.apps.documents.urls")),
    path("api/", include("erp_saas.apps.budgets.urls")),
    path("api/", include("erp_saas.apps.invoices.urls")),
    path("api/", include("erp_saas.apps.timesheets.urls")),
    path("api/", include("erp_saas.apps.audit.urls")),
]

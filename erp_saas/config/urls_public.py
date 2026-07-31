"""URLconf do schema público.

O schema público não tem os models de TENANT_APPS (projects, documents,
budgets, invoices, timesheets) — por isso ele usa um urlconf enxuto,
separado do usado dentro de cada tenant (ver config/urls.py).
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("erp_saas.apps.tenants.urls")),
]

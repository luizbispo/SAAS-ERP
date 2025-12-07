import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "erp_saas.config.settings")

app = Celery("erp_saas")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

from django.db import models


class Placeholder(models.Model):
    """Modelo base para manter a estrutura da app até a modelagem definitiva."""

    class Meta:
        abstract = True

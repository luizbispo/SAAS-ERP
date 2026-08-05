from rest_framework import serializers

from .models import AuditLogEntry


class AuditLogEntrySerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True, default=None)

    class Meta:
        model = AuditLogEntry
        fields = [
            "id",
            "app_label",
            "model_name",
            "object_id",
            "action",
            "user",
            "user_email",
            "snapshot",
            "created_at",
        ]
        read_only_fields = fields

from rest_framework import serializers

from .models import TimeEntry


class TimeEntrySerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = TimeEntry
        fields = [
            "id",
            "project",
            "user",
            "user_email",
            "date",
            "hours",
            "description",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "project", "created_at", "updated_at"]
        extra_kwargs = {"user": {"required": False}}

    def validate_user(self, value):
        request = self.context["request"]
        # Só a gestão pode lançar horas em nome de outra pessoa.
        if value != request.user and not request.user.is_management:
            raise serializers.ValidationError(
                "Você só pode lançar horas para si mesmo."
            )
        return value

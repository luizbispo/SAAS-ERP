from rest_framework import serializers

from erp_saas.apps.users.models import Role

from .models import Project, ProjectMember


class ProjectMemberSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    user_role = serializers.CharField(source="user.role", read_only=True)

    class Meta:
        model = ProjectMember
        fields = ["id", "user", "user_email", "user_role", "added_at"]
        read_only_fields = ["id", "added_at"]

    def validate_user(self, value):
        if value.role == Role.CLIENT:
            raise serializers.ValidationError(
                "Clientes não podem ser adicionados como membros da equipe; "
                "use o campo 'client' do projeto."
            )
        return value


class ProjectSerializer(serializers.ModelSerializer):
    members = ProjectMemberSerializer(many=True, read_only=True)
    manager_email = serializers.EmailField(source="manager.email", read_only=True)
    client_email = serializers.EmailField(source="client.email", read_only=True)

    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "description",
            "status",
            "start_date",
            "end_date",
            "manager",
            "manager_email",
            "client",
            "client_email",
            "created_by",
            "created_at",
            "updated_at",
            "members",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def validate_client(self, value):
        if value is not None and value.role != Role.CLIENT:
            raise serializers.ValidationError(
                "O campo 'client' deve apontar para um usuário com papel CLIENT."
            )
        return value

    def create(self, validated_data):
        request = self.context["request"]
        validated_data["created_by"] = request.user
        return super().create(validated_data)


class ProjectListSerializer(serializers.ModelSerializer):
    """Versão enxuta para listagens (evita N+1 nos membros)."""

    manager_email = serializers.EmailField(source="manager.email", read_only=True)

    class Meta:
        model = Project
        fields = ["id", "name", "status", "start_date", "end_date", "manager_email"]

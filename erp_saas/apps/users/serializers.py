from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Role, User


class UserSerializer(serializers.ModelSerializer):
    """Serializer de leitura/edição padrão (usado em listagens e /me)."""

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "role",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class UserAdminSerializer(UserSerializer):
    """Serializer usado por ADMIN/MANAGER, permite alterar role e is_active."""

    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields


class RegisterSerializer(serializers.ModelSerializer):
    """Cria um novo usuário dentro do tenant atual.

    Por padrão o papel é ENGINEER; apenas endpoints administrativos podem
    criar usuários com outros papéis (ver UserAdminViewSet).
    """

    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ["id", "email", "password", "full_name", "role"]
        read_only_fields = ["id"]

    def validate_role(self, value):
        # Auto-registro não pode criar ADMIN diretamente.
        if value == Role.ADMIN:
            raise serializers.ValidationError(
                "Não é possível se auto-registrar como administrador."
            )
        return value

    def create(self, validated_data):
        request = self.context["request"]
        validated_data["tenant"] = request.tenant
        return User.objects.create_user(**validated_data)


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Senha atual incorreta.")
        return value

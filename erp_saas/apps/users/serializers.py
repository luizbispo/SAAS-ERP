from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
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


class PasswordResetRequestSerializer(serializers.Serializer):
    """"Esqueci minha senha" — só valida o formato do e-mail.

    Propositalmente não valida se o e-mail existe: a view sempre responde
    200 independente disso, pra não deixar descobrir por tentativa e erro
    quais e-mails têm conta (enumeração de usuários)."""

    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Confirma o link de definição/redefinição de senha (uid+token) e
    troca a senha. Usado tanto por "esqueci minha senha" quanto pelo
    convite de usuário criado por um ADMIN/MANAGER (ver users/services.py)."""

    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, validators=[validate_password])

    def validate(self, attrs):
        try:
            user_id = force_str(urlsafe_base64_decode(attrs["uid"]))
            user = User.objects.get(pk=user_id)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            raise serializers.ValidationError("Link inválido ou expirado.")

        if not default_token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError("Link inválido ou expirado.")

        attrs["user"] = user
        return attrs

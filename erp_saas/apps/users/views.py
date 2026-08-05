from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .permissions import IsManagement
from .serializers import (
    ChangePasswordSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    UserAdminSerializer,
    UserSerializer,
)
from .services import send_password_setup_email


class RegisterView(generics.CreateAPIView):
    """Auto-registro de um novo usuário no tenant atual (papel padrão: ENGINEER)."""

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class MeView(APIView):
    """Retorna e atualiza os dados do usuário autenticado."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        # Usuário comum não pode alterar o próprio papel.
        serializer.validated_data.pop("role", None)
        serializer.validated_data.pop("is_active", None)
        serializer.save()
        return Response(serializer.data)


class ChangePasswordView(APIView):
    """Permite ao usuário autenticado trocar a própria senha."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserAdminViewSet(viewsets.ModelViewSet):
    """CRUD completo de usuários do tenant atual, restrito a ADMIN/MANAGER (RBAC).

    Users é uma tabela compartilhada (SHARED_APPS); por isso o queryset é
    sempre restrito ao tenant da requisição atual (request.tenant), para
    que um escritório nunca veja usuários de outro.
    """

    serializer_class = UserAdminSerializer
    permission_classes = [permissions.IsAuthenticated, IsManagement]

    def get_queryset(self):
        return User.objects.filter(tenant=self.request.tenant)

    def perform_create(self, serializer):
        # Nasce com senha inutilizável — só o link de convite (e-mail)
        # permite ativar a conta (ver users/services.py). Antes disso a
        # gente gerava uma senha aleatória sem nenhum jeito de entregá-la
        # ao usuário, o que deixava a conta permanentemente inacessível.
        serializer.save(tenant=self.request.tenant)
        serializer.instance.set_unusable_password()
        serializer.instance.save(update_fields=["password"])
        send_password_setup_email(serializer.instance, self.request, purpose="invite")


class PasswordResetRequestView(APIView):
    """"Esqueci minha senha" — dispara o e-mail se a conta existir.

    Sempre responde 200 com a mesma mensagem, exista ou não o e-mail, para
    não permitir enumerar contas por tentativa e erro.
    """

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = User.objects.filter(email__iexact=serializer.validated_data["email"]).first()
        if user is not None:
            send_password_setup_email(user, request, purpose="reset")

        return Response({"detail": "Se o e-mail existir, enviamos um link de redefinição."})


class PasswordResetConfirmView(APIView):
    """Confirma o link (uid+token) recebido por e-mail e define a nova senha.

    Mesmo endpoint serve tanto pra "esqueci minha senha" quanto pro convite
    de usuário criado por um ADMIN/MANAGER — nos dois casos o usuário só
    precisa definir uma senha nova pra conta ficar utilizável.
    """

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        return Response(status=status.HTTP_204_NO_CONTENT)

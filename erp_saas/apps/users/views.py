import secrets

from rest_framework import generics, permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .permissions import IsManagement
from .serializers import (
    ChangePasswordSerializer,
    RegisterSerializer,
    UserAdminSerializer,
    UserSerializer,
)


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
        # Cria com senha temporária aleatória; fluxo de convite/definição de
        # senha real fica para uma etapa futura (ex.: e-mail de ativação).
        password = secrets.token_urlsafe(16)
        serializer.save(tenant=self.request.tenant)
        serializer.instance.set_password(password)
        serializer.instance.save(update_fields=["password"])

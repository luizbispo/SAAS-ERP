"""Envio de e-mails de definição/redefinição de senha.

Cobre dois fluxos que compartilham o mesmo mecanismo (link com uid+token
via django.contrib.auth.tokens, que qualquer usuário pode "resgatar" pra
definir uma senha nova):

- "invite": ADMIN/MANAGER cria um usuário (UserAdminViewSet.perform_create)
  — a conta nasce com senha inutilizável (set_unusable_password), então o
  link é a única forma de ativá-la.
- "reset": auto-serviço de "esqueci minha senha" (PasswordResetRequestView).

Best-effort: falha de envio é logada, nunca derruba a request que disparou
o e-mail — criar um usuário continua funcionando mesmo com o SMTP fora do
ar; o link ainda pode ser reenviado depois.
"""

import logging

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

logger = logging.getLogger(__name__)


def build_password_setup_link(user, request) -> str:
    """Monta a URL do frontend (não da API) pra definir/redefinir a senha.

    Usa o mesmo host (subdomínio) da requisição atual — o frontend já
    resolve sua própria API por subdomínio (ver frontend/src/api/tenant.ts),
    então usar o host da requisição aqui garante que o link aponte pro
    tenant certo sem precisar consultar Domain.
    """
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    host = request.get_host().split(":")[0]
    return (
        f"{settings.FRONTEND_PROTOCOL}://{host}:{settings.FRONTEND_PORT}"
        f"/reset-password?uid={uid}&token={token}"
    )


def send_password_setup_email(user, request, *, purpose: str) -> None:
    """purpose: "invite" (conta recém-criada pelo admin) ou "reset" (esqueci a senha)."""
    link = build_password_setup_link(user, request)
    greeting = user.full_name or user.email

    if purpose == "invite":
        subject = "Você foi convidado(a) para o SAAS-ERP"
        message = (
            f"Olá, {greeting}!\n\n"
            f"Uma conta foi criada para você em {user.tenant.name}. "
            f"Defina sua senha para começar a usar o sistema:\n{link}\n"
        )
    else:
        subject = "Redefinição de senha — SAAS-ERP"
        message = (
            f"Olá, {greeting}!\n\n"
            "Recebemos um pedido de redefinição de senha para esta conta. "
            f"Se foi você, defina uma nova senha aqui:\n{link}\n\n"
            "Se não foi você, pode ignorar este e-mail — sua senha atual "
            "continua funcionando normalmente."
        )

    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])
    except Exception:  # noqa: BLE001 - envio de e-mail nunca deve derrubar a request
        logger.exception("Falha ao enviar e-mail de %s para %s", purpose, user.email)

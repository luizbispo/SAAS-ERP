from .context import set_current_request


class CurrentUserMiddleware:
    """Guarda a requisição atual num contextvar pra sinais de auditoria
    saberem quem fez a ação (ver context.py pro porquê de guardar a
    requisição em vez do usuário já resolvido)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        set_current_request(request)
        try:
            return self.get_response(request)
        finally:
            set_current_request(None)

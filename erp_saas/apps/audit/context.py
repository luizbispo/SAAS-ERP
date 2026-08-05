"""Guarda a requisição atual num contextvar, pra sinais post_save/post_delete
(que não recebem `request`) saberem quem fez a ação. Populado por
`CurrentUserMiddleware` (ver middleware.py).

Importante: guardamos a **requisição**, não `request.user` já resolvido.
DRF autentica via JWT dentro do próprio `APIView.dispatch()` — isso roda
*depois* que o middleware do Django (inclusive este) já chamou
`get_response(request)`, então em `CurrentUserMiddleware.__call__` ainda
não dá pra saber quem é o usuário. Só é seguro ler `request.user` mais
tarde, quando os sinais realmente disparam (durante a view, depois que o
DRF já autenticou) — por isso `get_current_user()` resolve sob demanda.
"""

from contextvars import ContextVar

_current_request_var: ContextVar = ContextVar("audit_current_request", default=None)


def set_current_request(request) -> None:
    _current_request_var.set(request)


def get_current_user():
    request = _current_request_var.get()
    if request is None:
        return None
    user = getattr(request, "user", None)
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    return user

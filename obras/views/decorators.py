from functools import wraps

from django.db import transaction
from django.views.decorators.http import require_http_methods


def atomic_post(view):
    """O SQLite usa IMMEDIATE. Reserve a escrita apenas para o POST, antes de validar o estado."""
    write = transaction.atomic(view)

    @wraps(view)
    @require_http_methods(["GET", "HEAD", "POST"])
    def dispatch(request, *args, **kwargs):
        handler = write if request.method == "POST" else view
        return handler(request, *args, **kwargs)

    return dispatch

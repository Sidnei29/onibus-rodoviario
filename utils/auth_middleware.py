from functools import wraps
from flask import session, redirect, url_for


def login_required(f):
    """Decorador que protege rotas, exigindo sessão ativa do motorista."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "motorista_id" not in session:
            return redirect(url_for("login_page"))
        return f(*args, **kwargs)
    return decorated

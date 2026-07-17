"""Decorators for authentication and authorization boundaries."""

from functools import wraps
from typing import Callable, ParamSpec, TypeVar, cast

from flask import jsonify, session

P = ParamSpec("P")
R = TypeVar("R")


def login_required(view: Callable[P, R]) -> Callable[P, R]:
    """Require an authenticated Flask session for a view.

    Args:
        view: Flask view function to protect.

    Returns:
        The wrapped view function.
    """

    @wraps(view)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        if "usuario" not in session:
            response = jsonify({"success": False, "message": "No autenticado"}), 401
            return cast(R, response)
        return view(*args, **kwargs)

    return wrapper

from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import (
    AuthenticationFailed,
    InvalidToken,
    TokenError,
)


@database_sync_to_async
def get_user(raw_token):
    auth = JWTAuthentication()
    try:
        return auth.get_user(auth.get_validated_token(raw_token))
    except (InvalidToken, TokenError, AuthenticationFailed):
        return AnonymousUser()


class JWTAuthMiddleware:
    """Reads the access token from 'Authorization: Bearer <token>' or
    from '?token=<token>' (browsers cannot set WebSocket headers)."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        token = None
        header = dict(scope.get("headers", [])).get(b"authorization", b"")
        parts = header.split()
        if len(parts) == 2 and parts[0].lower() == b"bearer":
            token = parts[1].decode("latin-1")
        else:
            query = parse_qs(scope.get("query_string", b"").decode("latin-1"))
            token = query.get("token", [None])[0]

        scope = dict(scope)
        scope["user"] = await get_user(token) if token else AnonymousUser()
        return await self.app(scope, receive, send)

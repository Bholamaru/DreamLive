"""
WebSocket authentication that reuses your REST_FRAMEWORK
DEFAULT_AUTHENTICATION_CLASSES, so the same token works for HTTP and WebSocket.

Token is read from the `Authorization` header, or from `?token=...`.
"""
import logging
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.middleware import BaseMiddleware
from django.contrib.auth.models import AnonymousUser
from django.http import HttpRequest
from rest_framework.exceptions import APIException
from rest_framework.request import Request
from rest_framework.settings import api_settings

logger = logging.getLogger(__name__)


@database_sync_to_async
def get_user(token):
    # try the token as sent, then with the common prefixes
    candidates = [token] if " " in token else [f"Bearer {token}", f"Token {token}", token]

    for header in candidates:
        for auth_class in api_settings.DEFAULT_AUTHENTICATION_CLASSES:
            django_request = HttpRequest()
            django_request.method = "GET"
            django_request.META["HTTP_AUTHORIZATION"] = header
            try:
                result = auth_class().authenticate(Request(django_request))
            except APIException:
                continue  # wrong format or invalid token for this class
            except Exception:
                logger.exception("WebSocket auth error in %s", auth_class.__name__)
                continue
            if result and result[0].is_active:
                return result[0]

    return AnonymousUser()


class TokenAuthMiddleware(BaseMiddleware):

    async def __call__(self, scope, receive, send):
        headers = dict(scope.get("headers", []))
        token = headers.get(b"authorization", b"").decode("latin1").strip()

        if not token:
            query = parse_qs(scope.get("query_string", b"").decode("latin1"))
            token = query.get("token", [""])[0].strip()

        scope = dict(scope)
        scope["user"] = await get_user(token) if token else AnonymousUser()
        return await super().__call__(scope, receive, send)

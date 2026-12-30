# """
# ASGI config for config project: HTTP goes to Django, WebSockets to Channels.
# """

# import os

# from django.core.asgi import get_asgi_application

# os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# # Must run before importing anything that touches models.
# django_asgi_app = get_asgi_application()

# from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402

# from apps.chat.middleware import JWTAuthMiddleware  # noqa: E402
# from apps.chat.routing import websocket_urlpatterns  # noqa: E402

# application = ProtocolTypeRouter({
#     "http": django_asgi_app,
#     "websocket": JWTAuthMiddleware(URLRouter(websocket_urlpatterns)),
# })



"""
ASGI config for config project: HTTP goes to Django, WebSockets to Channels.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# Must run before importing anything that touches models.
django_asgi_app = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402

from apps.chat.middleware import JWTAuthMiddleware  # noqa: E402
from apps.chat.routing import websocket_urlpatterns as chat_urlpatterns  # noqa: E402
from apps.rooms.routing import websocket_urlpatterns as room_urlpatterns  # noqa: E402

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": JWTAuthMiddleware(
        URLRouter(chat_urlpatterns + room_urlpatterns)
    ),
})
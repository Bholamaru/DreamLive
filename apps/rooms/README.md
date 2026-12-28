# Rooms: seats + group chat (Django Channels)

## 1. Install
    pip install channels channels-redis daphne

## 2. settings.py
    INSTALLED_APPS = [
        "daphne",          # must be at the top
        ...
        "channels",
        "apps.rooms",
    ]

    ASGI_APPLICATION = "YOURPROJECT.asgi.application"

    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {"hosts": [("127.0.0.1", 6379)]},
        }
    }

## 3. asgi.py
    import os
    from django.core.asgi import get_asgi_application

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "YOURPROJECT.settings")
    django_asgi_app = get_asgi_application()   # keep this above the imports below

    from channels.routing import ProtocolTypeRouter, URLRouter
    from apps.rooms.middleware import TokenAuthMiddleware
    from apps.rooms.routing import websocket_urlpatterns

    application = ProtocolTypeRouter({
        "http": django_asgi_app,
        "websocket": TokenAuthMiddleware(URLRouter(websocket_urlpatterns)),
    })

If your project already has WebSocket routes, add `websocket_urlpatterns` to your
existing list instead of replacing it.

## 4. Migrate and run
    python manage.py migrate rooms
    redis-server
    python manage.py runserver        # daphne serves HTTP and WebSocket

Production: `daphne -b 127.0.0.1 -p 8001 YOURPROJECT.asgi:application`, and in Nginx:

    location /ws/ {
        proxy_pass http://127.0.0.1:8001;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_read_timeout 120s;
    }

## REST
| Method | URL (under your rooms prefix) | Use |
|---|---|---|
| POST | create/ | now accepts `seat_count` (1-20, default 8) |
| GET | all/ | now returns `seat_count`, `online_count` |
| GET | <id>/ | room detail with `members` and `seats` |

## WebSocket
`ws://HOST/ws/rooms/<room_id>/?token=<token>` (or send an `Authorization` header).
Connecting = entering the room. Closing = exiting.

### Client sends
    {"action": "take_seat", "seat_number": 2}    (also used to change seat)
    {"action": "leave_seat"}
    {"action": "send_message", "message": "Hello"}
    {"action": "exit_room"}
    {"action": "ping"}                           REQUIRED every 25 seconds

A client that stops pinging for 75 seconds is removed from the room.

### Server sends
| type | data | show as |
|---|---|---|
| room_state | you, room, members, seats, online_count, messages (last 50) | initial screen |
| user_joined | user, online_count | "Ram joined" |
| seat_taken | user, seat_number, seats | "Ram took seat 2" |
| seat_left | user, seat_number, seats | "Ram left seat 2" |
| user_left | user, online_count | "Ram left the room" |
| message | id, sender, message, created_at | chat bubble |
| pong | | |
| error | code, message | toast |

`user` / `sender` is `{id, username, full_name}`.
Close codes: 4001 bad token, 4004 no such room, 4008 removed (reconnect).

## React Native example
    const ws = new WebSocket(`wss://HOST/ws/rooms/${roomId}/?token=${token}`);
    let timer;
    ws.onopen = () => {
      timer = setInterval(() => ws.send(JSON.stringify({action: "ping"})), 25000);
    };
    ws.onmessage = (e) => handleEvent(JSON.parse(e.data));
    ws.onclose = () => clearInterval(timer);

## Rules
- Anyone in the room can chat, seated or not. For seated users only, add this in
  `services.send_message`:
      if not RoomSeat.objects.filter(room_id=room_id, user=user).exists():
          raise RoomError("not_seated", "Take a seat to chat.")
- One seat per user; taking another seat moves you.
- Exiting or losing the connection frees the seat.
- Join/leave/seat notices are live only; chat messages are saved.

## Tests
    pip install daphne
    python manage.py test apps.rooms
`tests.py` creates users with `username` and `password`; change `setUp` if your
User model needs other fields.

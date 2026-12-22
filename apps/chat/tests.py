from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.test import TransactionTestCase, override_settings
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from config.asgi import application

User = get_user_model()
MEMORY_LAYER = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}


@override_settings(CHANNEL_LAYERS=MEMORY_LAYER)
class ChatTests(TransactionTestCase):
    def setUp(self):
        self.a, self.b, self.c = [
            User.objects.create_user(
                username=name, email=f"{name}@x.com", password="pass-12345!"
            )
            for name in ("asha", "bala", "chand")
        ]

    def client_for(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def test_rest_flow(self):
        a, b = self.client_for(self.a), self.client_for(self.b)
        url = f"/api/chat/users/{self.b.id}/messages/"

        self.assertEqual(a.post(url, {"text": " hi "}, format="json").status_code, 201)
        b.post(f"/api/chat/users/{self.a.id}/messages/", {"text": "hello"}, format="json")

        history = a.get(url).data
        self.assertEqual([m["text"] for m in history["results"]], ["hello", "hi"])

        inbox = b.get("/api/chat/conversations/").data
        self.assertEqual(inbox["count"], 1)
        self.assertEqual(inbox["results"][0]["unread_count"], 1)

        read = b.post(f"/api/chat/users/{self.a.id}/read/")
        self.assertEqual(read.data["marked_read"], 1)
        inbox = b.get("/api/chat/conversations/").data
        self.assertEqual(inbox["results"][0]["unread_count"], 0)

    def test_outsider_sees_nothing(self):
        self.client_for(self.a).post(
            f"/api/chat/users/{self.b.id}/messages/", {"text": "secret"}, format="json"
        )
        c = self.client_for(self.c)
        self.assertEqual(c.get("/api/chat/conversations/").data["count"], 0)
        for user in (self.a, self.b):
            self.assertEqual(c.get(f"/api/chat/users/{user.id}/messages/").data["count"], 0)

    def test_validation(self):
        a = self.client_for(self.a)
        post = lambda uid, body: a.post(
            f"/api/chat/users/{uid}/messages/", body, format="json"
        ).status_code
        self.assertEqual(post(self.a.id, {"text": "x"}), 400)
        self.assertEqual(post(9999, {"text": "x"}), 404)
        self.assertEqual(post(self.b.id, {"text": "   "}), 400)
        self.assertEqual(post(self.b.id, {"text": "x" * 4001}), 400)
        self.assertEqual(post(self.b.id, ["not", "an", "object"]), 400)
        self.assertEqual(APIClient().get("/api/chat/conversations/").status_code, 401)

    async def connect(self, user):
        socket = WebsocketCommunicator(
            application, f"/ws/chat/?token={AccessToken.for_user(user)}"
        )
        connected, _ = await socket.connect()
        self.assertTrue(connected)
        return socket

    async def test_websocket_flow(self):
        a = await self.connect(self.a)
        b = await self.connect(self.b)
        c = await self.connect(self.c)

        await a.send_json_to({"type": "message.send", "to": self.b.id, "text": "yo"})
        for socket in (a, b):
            event = await socket.receive_json_from()
            self.assertEqual(event["type"], "message.new")
            self.assertEqual(event["message"]["text"], "yo")
        self.assertTrue(await c.receive_nothing())

        await b.send_json_to({"type": "typing", "to": self.a.id})
        self.assertEqual((await a.receive_json_from())["type"], "typing")

        await b.send_json_to({"type": "message.read", "to": self.a.id})
        self.assertEqual((await a.receive_json_from())["type"], "message.read")
        self.assertEqual((await b.receive_json_from())["type"], "message.read")

        for bad in ("not json", "[1]", '{"type": "message.send", "to": "2"}'):
            await c.send_to(text_data=bad)
            self.assertEqual((await c.receive_json_from())["type"], "error")

        for socket in (a, b, c):
            await socket.disconnect()

    async def test_bad_token_is_closed(self):
        socket = WebsocketCommunicator(application, "/ws/chat/?token=junk")
        await socket.connect()
        output = await socket.receive_output()
        self.assertEqual(output, {"type": "websocket.close", "code": 4001})

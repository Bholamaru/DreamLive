from datetime import timedelta

from channels.db import database_sync_to_async
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from . import services
from .models import Room, RoomConnection, RoomMessage, RoomSeat
from .routing import websocket_urlpatterns

IN_MEMORY = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}


@override_settings(CHANNEL_LAYERS=IN_MEMORY)
class RoomSocketTests(TransactionTestCase):

    def setUp(self):
        # adjust these fields if your User model needs more
        User = get_user_model()
        self.ram = User.objects.create_user(username="ram", email="ram@example.com", password="x")
        self.sam = User.objects.create_user(username="sam", email="sam@example.com", password="x")
        self.room = Room.objects.create(room_name="Test", created_by=self.ram, seat_count=4)

    async def enter(self, user, room_id=None):
        ws = WebsocketCommunicator(
            URLRouter(websocket_urlpatterns), f"/ws/rooms/{room_id or self.room.pk}/"
        )
        ws.scope["user"] = user
        connected, _ = await ws.connect()
        self.assertTrue(connected)
        return ws

    async def get(self, ws, type_):
        data = await ws.receive_json_from(timeout=3)
        self.assertEqual(data["type"], type_, data)
        return data

    async def enter_both(self):
        ram = await self.enter(self.ram)
        await self.get(ram, "room_state")
        await self.get(ram, "user_joined")
        sam = await self.enter(self.sam)
        state = await self.get(sam, "room_state")
        self.assertEqual(state["online_count"], 2)
        for ws in (ram, sam):
            event = await self.get(ws, "user_joined")
            self.assertEqual(event["user"]["username"], "sam")
        return ram, sam

    async def test_seats_chat_and_exit(self):
        ram, sam = await self.enter_both()

        await ram.send_json_to({"action": "take_seat", "seat_number": 1})
        for ws in (ram, sam):
            event = await self.get(ws, "seat_taken")
            self.assertEqual(event["seats"][0]["user"]["username"], "ram")

        await sam.send_json_to({"action": "take_seat", "seat_number": 1})
        self.assertEqual((await self.get(sam, "error"))["code"], "seat_taken")

        # moving seat frees the old one
        await ram.send_json_to({"action": "take_seat", "seat_number": 2})
        for ws in (ram, sam):
            self.assertEqual((await self.get(ws, "seat_left"))["seat_number"], 1)
            self.assertEqual((await self.get(ws, "seat_taken"))["seat_number"], 2)

        await sam.send_json_to({"action": "send_message", "message": "  hello  "})
        for ws in (ram, sam):
            self.assertEqual((await self.get(ws, "message"))["message"], "hello")

        await ram.send_json_to({"action": "leave_seat"})
        for ws in (ram, sam):
            await self.get(ws, "seat_left")

        await ram.send_json_to({"action": "take_seat", "seat_number": 3})
        for ws in (ram, sam):
            await self.get(ws, "seat_taken")

        # exit while seated: seat is freed, then the exit is announced
        await ram.send_json_to({"action": "exit_room"})
        await self.get(sam, "seat_left")
        self.assertEqual((await self.get(sam, "user_left"))["online_count"], 1)
        self.assertEqual(await RoomSeat.objects.acount(), 0)
        self.assertEqual(await RoomMessage.objects.acount(), 1)
        await sam.disconnect()
        self.assertEqual(await RoomConnection.objects.acount(), 0)

    async def test_dropped_connection_frees_seat(self):
        ram, sam = await self.enter_both()
        await ram.send_json_to({"action": "take_seat", "seat_number": 1})
        for ws in (ram, sam):
            await self.get(ws, "seat_taken")
        await ram.disconnect()
        await self.get(sam, "seat_left")
        await self.get(sam, "user_left")
        await sam.disconnect()

    async def test_second_device_keeps_user_in_room(self):
        ram, sam = await self.enter_both()
        ram2 = await self.enter(self.ram)
        await self.get(ram2, "room_state")
        await ram2.disconnect()
        self.assertTrue(await sam.receive_nothing())
        await ram.disconnect()
        await self.get(sam, "user_left")
        await sam.disconnect()

    async def test_stale_connection_is_removed_on_ping(self):
        ram, sam = await self.enter_both()
        await ram.send_json_to({"action": "take_seat", "seat_number": 1})
        for ws in (ram, sam):
            await self.get(ws, "seat_taken")
        await database_sync_to_async(
            RoomConnection.objects.filter(user=self.ram).update
        )(last_seen=timezone.now() - services.STALE_AFTER - timedelta(seconds=1))
        await sam.send_json_to({"action": "ping"})
        await self.get(sam, "pong")
        await self.get(sam, "seat_left")
        await self.get(sam, "user_left")
        await ram.disconnect()
        await sam.disconnect()

    async def test_bad_input(self):
        ws = await self.enter(self.ram)
        await self.get(ws, "room_state")
        await self.get(ws, "user_joined")
        cases = [
            ("not json", "bad_request"),
            ("[1]", "bad_request"),
            ('{"action": "fly"}', "unknown_action"),
            ('{"action": "take_seat", "seat_number": 99}', "invalid_seat"),
            ('{"action": "take_seat", "seat_number": "1"}', "invalid_seat"),
            ('{"action": "leave_seat"}', "not_seated"),
            ('{"action": "send_message", "message": "   "}', "empty_message"),
        ]
        for raw, code in cases:
            await ws.send_to(text_data=raw)
            self.assertEqual((await self.get(ws, "error"))["code"], code, raw)
        await ws.disconnect()

    async def test_rejects_anonymous_and_missing_room(self):
        for user, room_id, code in ((AnonymousUser(), None, 4001), (self.ram, 999999, 4004)):
            ws = await self.enter(user, room_id)
            output = await ws.receive_output(timeout=3)
            self.assertEqual(output, {"type": "websocket.close", "code": code})
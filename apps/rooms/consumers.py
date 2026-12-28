import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from . import services


class RoomConsumer(AsyncJsonWebsocketConsumer):
    """ws/rooms/<room_id>/ : connecting = entering the room."""

    joined = False

    async def connect(self):
        self.user = self.scope.get("user")
        self.room_id = self.scope["url_route"]["kwargs"]["room_id"]
        self.group = f"room_{self.room_id}"

        # accept first so the client receives the close code
        await self.accept()

        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return

        # join the group before reading state, so no event is missed
        await self.channel_layer.group_add(self.group, self.channel_name)
        try:
            events = await database_sync_to_async(services.join_room)(
                self.room_id, self.user, self.channel_name
            )
        except services.RoomError:
            await self.channel_layer.group_discard(self.group, self.channel_name)
            await self.close(code=4004)
            return
        self.joined = True

        state = await database_sync_to_async(services.get_state)(self.room_id)
        await self.send_json({"type": "room_state", "you": services.user_data(self.user), **state})
        await self.broadcast(events)

    async def disconnect(self, code):
        await self.leave()

    async def leave(self):
        if not self.joined:
            return
        self.joined = False
        await self.channel_layer.group_discard(self.group, self.channel_name)
        events = await database_sync_to_async(services.leave_room)(
            self.room_id, self.user, self.channel_name
        )
        await self.broadcast(events)

    async def receive(self, text_data=None, bytes_data=None):
        try:
            data = json.loads(text_data or "")
        except ValueError:
            data = None
        if not isinstance(data, dict):
            await self.send_error("bad_request", "Send a JSON object.")
            return
        await self.receive_json(data)

    async def receive_json(self, data):
        if not self.joined:
            return

        action = data.get("action")
        args = (self.room_id, self.user, self.channel_name)

        try:
            if action == "take_seat":
                events = await database_sync_to_async(services.take_seat)(
                    *args, data.get("seat_number")
                )
            elif action == "leave_seat":
                events = await database_sync_to_async(services.leave_seat)(*args)
            elif action == "send_message":
                events = await database_sync_to_async(services.send_message)(
                    *args, data.get("message")
                )
            elif action == "ping":
                events = await database_sync_to_async(services.heartbeat)(
                    self.room_id, self.channel_name
                )
                await self.send_json({"type": "pong"})
            elif action == "exit_room":
                await self.leave()
                await self.close(code=1000)
                return
            else:
                await self.send_error("unknown_action", "Unknown action.")
                return
        except services.RoomError as exc:
            await self.send_error(exc.code, exc.message)
            if exc.code == "not_in_room":
                await self.close(code=4008)
            return

        await self.broadcast(events)

    async def send_error(self, code, message):
        await self.send_json({"type": "error", "code": code, "message": message})

    async def broadcast(self, events):
        for event in events:
            await self.channel_layer.group_send(
                self.group, {"type": "room.event", "payload": event}
            )

    async def room_event(self, event):
        await self.send_json(event["payload"])

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from . import services


class ChatConsumer(AsyncJsonWebsocketConsumer):
    """One socket per logged-in device. It carries all of that user's chats."""

    async def connect(self):
        self.user = self.scope["user"]
        self.group = None

        if not self.user.is_authenticated:
            # Accept first so the client receives the 4001 close code.
            await self.accept()
            await self.close(code=4001)
            return

        self.group = services.user_group(self.user.id)
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if self.group:
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None, **kwargs):
        try:
            content = await self.decode_json(text_data)
        except (TypeError, ValueError):
            return await self.send_error("Send valid JSON.")
        if not isinstance(content, dict):
            return await self.send_error("Send a JSON object.")
        await self.receive_json(content)

    async def receive_json(self, content, **kwargs):
        if self.group is None:
            return

        action = content.get("type")
        to = content.get("to")
        if type(to) is not int:
            return await self.send_error("'to' must be a user id (number).")

        try:
            if action == "message.send":
                await database_sync_to_async(services.send_message)(
                    self.user, to, content.get("text")
                )
            elif action == "message.read":
                await database_sync_to_async(services.mark_read)(self.user, to)
            elif action == "typing":
                await database_sync_to_async(services.get_recipient)(self.user, to)
                await self.channel_layer.group_send(
                    services.user_group(to),
                    {
                        "type": "chat.event",
                        "event": {
                            "type": "typing",
                            "from": self.user.id,
                            "is_typing": bool(content.get("is_typing", True)),
                        },
                    },
                )
            else:
                await self.send_error("Unknown type.")
        except services.ChatError as error:
            await self.send_error(str(error))

    async def chat_event(self, message):
        await self.send_json(message["event"])

    async def send_error(self, detail):
        await self.send_json({"type": "error", "detail": detail})

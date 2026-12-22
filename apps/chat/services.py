"""Chat logic shared by the REST views and the WebSocket consumer."""
import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from .models import Conversation, Message

logger = logging.getLogger(__name__)
User = get_user_model()
MAX_LENGTH = Message._meta.get_field("text").max_length


class ChatError(Exception):
    pass


def user_group(user_id):
    return f"chat_user_{user_id}"


def get_recipient(sender, user_id):
    if user_id == sender.id:
        raise ChatError("You cannot chat with yourself.")
    try:
        return User.objects.get(id=user_id, is_active=True)
    except (User.DoesNotExist, ValueError, OverflowError):
        raise ChatError("User not found.")


def find_conversation(user_a, user_b):
    low, high = sorted([user_a.id, user_b.id])
    return Conversation.objects.filter(user_low_id=low, user_high_id=high).first()


def message_payload(message, recipient_id):
    return {
        "id": message.id,
        "conversation_id": message.conversation_id,
        "sender_id": message.sender_id,
        "recipient_id": recipient_id,
        "text": message.text,
        "created_at": message.created_at.isoformat(),
        "read_at": message.read_at.isoformat() if message.read_at else None,
    }


def push(user_ids, event):
    """Deliver an event to every open socket of these users. A Redis
    outage must not fail a request whose data is already saved."""
    try:
        layer = get_channel_layer()
        for user_id in user_ids:
            async_to_sync(layer.group_send)(
                user_group(user_id), {"type": "chat.event", "event": event}
            )
    except Exception:
        logger.exception("Could not push chat event")


def send_message(sender, recipient_id, text):
    if not isinstance(text, str) or not text.strip():
        raise ChatError("Message text is required.")
    text = text.strip()
    if len(text) > MAX_LENGTH:
        raise ChatError(f"Message is longer than {MAX_LENGTH} characters.")
    if "\x00" in text:
        raise ChatError("Message contains invalid characters.")

    recipient = get_recipient(sender, recipient_id)
    low, high = sorted([sender.id, recipient.id])

    # Outside the transaction: on SQLite, a transaction that reads before it
    # writes fails with "database is locked" when another write is running.
    conversation, _ = Conversation.objects.get_or_create(
        user_low_id=low, user_high_id=high
    )
    with transaction.atomic():
        message = Message.objects.create(
            conversation=conversation, sender=sender, text=text
        )
        conversation.last_message_at = message.created_at
        conversation.save(update_fields=["last_message_at"])

    data = message_payload(message, recipient.id)
    push([recipient.id, sender.id], {"type": "message.new", "message": data})
    return data


def mark_read(reader, other_id):
    other = get_recipient(reader, other_id)
    conversation = find_conversation(reader, other)
    if conversation is None:
        return 0

    now = timezone.now()
    count = conversation.messages.filter(
        sender=other, read_at__isnull=True
    ).update(read_at=now)

    if count:
        push([other.id, reader.id], {
            "type": "message.read",
            "conversation_id": conversation.id,
            "reader_id": reader.id,
            "read_at": now.isoformat(),
        })
    return count
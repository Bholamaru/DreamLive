"""
All room rules live here. The WebSocket consumer only calls these functions.

Functions that change something return a list of events to broadcast to the room.
"""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from .models import Room, RoomConnection, RoomMessage, RoomSeat

# The client must send {"action": "ping"} more often than this.
STALE_AFTER = timedelta(seconds=75)
MAX_MESSAGE_LENGTH = 1000
RECENT_MESSAGES = 50


class RoomError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


# ---------- data shapes ----------

def user_data(user):
    return {
        "id": user.pk,
        "username": user.get_username(),
        "full_name": getattr(user, "full_name", "") or "",
    }


def message_data(msg):
    return {
        "id": msg.pk,
        "sender": user_data(msg.sender),
        "message": msg.message,
        "created_at": msg.created_at.isoformat(),
    }


def get_seats(room):
    """Every seat from 1 to seat_count; user is null when the seat is empty."""
    taken = {s.seat_number: s.user for s in room.seats.select_related("user")}
    return [
        {"seat_number": n, "user": user_data(taken[n]) if n in taken else None}
        for n in range(1, room.seat_count + 1)
    ]


def active_connections(room):
    return room.connections.filter(last_seen__gte=timezone.now() - STALE_AFTER)


def get_members(room):
    members = {}
    for conn in active_connections(room).select_related("user").order_by("joined_at", "id"):
        members.setdefault(conn.user_id, user_data(conn.user))
    return list(members.values())


def get_state(room_id):
    room = Room.objects.get(pk=room_id)
    recent = room.messages.select_related("sender")[:RECENT_MESSAGES]
    members = get_members(room)
    return {
        "room": {"id": room.pk, "room_name": room.room_name, "seat_count": room.seat_count},
        "members": members,
        "online_count": len(members),
        "seats": get_seats(room),
        "messages": [message_data(m) for m in reversed(list(recent))],
    }


# ---------- internal helpers ----------

def _lock_room(room_id):
    """Serialises join/leave/seat changes within one room."""
    try:
        return Room.objects.select_for_update().get(pk=room_id)
    except Room.DoesNotExist:
        raise RoomError("room_not_found", "Room not found.")


def _online_count(room):
    return room.connections.values("user_id").distinct().count()


def _free_seat(room, user):
    seat = room.seats.filter(user=user).first()
    if not seat:
        return []
    number = seat.seat_number
    seat.delete()
    return [{
        "type": "seat_left",
        "user": user_data(user),
        "seat_number": number,
        "seats": get_seats(room),
    }]


def _user_gone(room, user):
    """If the user has no connection left, free their seat and announce the exit."""
    if room.connections.filter(user=user).exists():
        return []  # still in the room on another device
    events = _free_seat(room, user)
    events.append({
        "type": "user_left",
        "user": user_data(user),
        "online_count": _online_count(room),
    })
    return events


def _purge_stale(room):
    """Remove connections that died without a proper disconnect (crash, network loss)."""
    stale = list(
        room.connections.filter(last_seen__lt=timezone.now() - STALE_AFTER)
        .select_related("user")
    )
    if not stale:
        return []
    RoomConnection.objects.filter(pk__in=[c.pk for c in stale]).delete()
    events = []
    for user in {c.user_id: c.user for c in stale}.values():
        events += _user_gone(room, user)
    return events


def _require_present(room_id, channel_name):
    if not RoomConnection.objects.filter(room_id=room_id, channel_name=channel_name).exists():
        raise RoomError("not_in_room", "You are no longer in this room. Please reconnect.")


# ---------- actions ----------

@transaction.atomic
def join_room(room_id, user, channel_name):
    room = _lock_room(room_id)
    events = _purge_stale(room)
    already_here = room.connections.filter(user=user).exists()
    RoomConnection.objects.create(
        room=room, user=user, channel_name=channel_name, last_seen=timezone.now()
    )
    if not already_here:
        events.append({
            "type": "user_joined",
            "user": user_data(user),
            "online_count": _online_count(room),
        })
    return events


@transaction.atomic
def leave_room(room_id, user, channel_name):
    try:
        room = _lock_room(room_id)
    except RoomError:
        return []  # room was deleted
    deleted, _ = room.connections.filter(channel_name=channel_name).delete()
    return _user_gone(room, user) if deleted else []


@transaction.atomic
def heartbeat(room_id, channel_name):
    updated = RoomConnection.objects.filter(
        room_id=room_id, channel_name=channel_name
    ).update(last_seen=timezone.now())
    if not updated:
        _require_present(room_id, channel_name)
    return _purge_stale(_lock_room(room_id))


@transaction.atomic
def take_seat(room_id, user, channel_name, seat_number):
    room = _lock_room(room_id)
    _require_present(room_id, channel_name)

    if type(seat_number) is not int or not 1 <= seat_number <= room.seat_count:
        raise RoomError("invalid_seat", f"seat_number must be from 1 to {room.seat_count}.")

    holder = room.seats.filter(seat_number=seat_number).first()
    if holder:
        if holder.user_id == user.pk:
            return []
        raise RoomError("seat_taken", "This seat is already taken.")

    events = _free_seat(room, user)  # moving from another seat
    RoomSeat.objects.create(room=room, user=user, seat_number=seat_number)
    events.append({
        "type": "seat_taken",
        "user": user_data(user),
        "seat_number": seat_number,
        "seats": get_seats(room),
    })
    return events


@transaction.atomic
def leave_seat(room_id, user, channel_name):
    room = _lock_room(room_id)
    _require_present(room_id, channel_name)
    events = _free_seat(room, user)
    if not events:
        raise RoomError("not_seated", "You are not on a seat.")
    return events


@transaction.atomic
def send_message(room_id, user, channel_name, text):
    _require_present(room_id, channel_name)
    if not isinstance(text, str) or not text.strip():
        raise RoomError("empty_message", "Message cannot be empty.")
    text = text.strip()
    if len(text) > MAX_MESSAGE_LENGTH:
        raise RoomError("message_too_long", f"Maximum {MAX_MESSAGE_LENGTH} characters.")
    msg = RoomMessage.objects.create(room_id=room_id, sender=user, message=text)
    return [{"type": "message", **message_data(msg)}]

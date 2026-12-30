from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Room(models.Model):

    room_name = models.CharField(max_length=150)

    room_profile = models.ImageField(
        upload_to="rooms/profiles/",
        null=True,
        blank=True
    )

    room_description = models.TextField(
        blank=True,
        default=""
    )

    seat_count = models.PositiveSmallIntegerField(
        default=8,
        validators=[MinValueValidator(1), MaxValueValidator(20)]
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_rooms"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.room_name


class RoomConnection(models.Model):
    """One row per open WebSocket. A user is "in the room" while they have one."""

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="connections")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="room_connections"
    )
    channel_name = models.CharField(max_length=255, unique=True)
    joined_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(db_index=True)

    def __str__(self):
        return f"{self.user} in {self.room}"


class RoomSeat(models.Model):
    """A row exists only while a seat is occupied."""

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="seats")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="room_seats"
    )
    seat_number = models.PositiveSmallIntegerField()
    taken_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # two users can never hold the same seat
            models.UniqueConstraint(fields=["room", "seat_number"], name="uniq_room_seat"),
            # one user can hold only one seat per room
            models.UniqueConstraint(fields=["room", "user"], name="uniq_room_seat_user"),
        ]

    def __str__(self):
        return f"{self.room} seat {self.seat_number}: {self.user}"


class RoomMessage(models.Model):

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="room_messages"
    )
    message = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.sender}: {self.message[:30]}"



from django.db import models


class Gift(models.Model):
    name = models.CharField(max_length=150)
    img = models.FileField(
        upload_to="gifts/",
        blank=True,
        null=True
    )
    description = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["-created_at"]

from django.db import models
from django.conf import settings


class GiftTransaction(models.Model):
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_gifts"
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="received_gifts"
    )
    gift = models.ForeignKey(
        "Gift",
        on_delete=models.CASCADE,
        related_name="transactions"
    )
    sent_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender} sent {self.gift.name} to {self.receiver}"

    class Meta:
        ordering = ["-sent_at"]
from django.db import models

# Create your models here.
from django.db import models
from django.conf import settings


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

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_rooms"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.room_name
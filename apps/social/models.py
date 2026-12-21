from django.db import models

# Create your models here.

from django.db import models
from django.conf import settings
from django.db.models import Q


class FollowRequest(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
    ]

    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_follow_requests"
    )

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="received_follow_requests"
    )

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default="pending"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["requester", "recipient"],
                name="unique_follow_request"
            ),
            models.CheckConstraint(
                condition=~Q(requester=models.F("recipient")),
                name="prevent_self_follow_request"
            ),
        ]

        indexes = [
            models.Index(fields=["recipient", "status"]),
            models.Index(fields=["requester", "status"]),
        ]

    def __str__(self):
        return f"{self.requester} -> {self.recipient} ({self.status})"


from django.db import models
from django.conf import settings
from django.core.validators import FileExtensionValidator


class Post(models.Model):

    POST_TYPE_CHOICES = [
        ("photo", "Photo"),
        ("video", "Video"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="posts"
    )

    post_type = models.CharField(
        max_length=10,
        choices=POST_TYPE_CHOICES
    )

    media = models.FileField(
        upload_to="posts/",
        validators=[
            FileExtensionValidator(
                allowed_extensions=[
                    "jpg", "jpeg", "png", "webp",
                    "mp4", "mov", "webm"
                ]
            )
        ]
    )

    description = models.TextField(
        max_length=2000,
        blank=True,
        default=""
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user} - {self.post_type}"


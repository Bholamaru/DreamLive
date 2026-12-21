
from rest_framework import serializers
from .models import FollowRequest


class FollowRequestSerializer(serializers.ModelSerializer):

    requester_id = serializers.IntegerField(
        source="requester.id",
        read_only=True
    )

    requester_name = serializers.CharField(
        source="requester.full_name",
        read_only=True
    )

    requester_username = serializers.CharField(
        source="requester.username",
        read_only=True
    )

    recipient_id = serializers.IntegerField(
        source="recipient.id",
        read_only=True
    )

    recipient_name = serializers.CharField(
        source="recipient.full_name",
        read_only=True
    )

    class Meta:
        model = FollowRequest
        fields = [
            "id",
            "requester_id",
            "requester_name",
            "requester_username",
            "recipient_id",
            "recipient_name",
            "status",
            "created_at",
        ]

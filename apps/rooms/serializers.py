from rest_framework import serializers

from . import services
from .models import Room


class RoomCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Room
        fields = [
            "id",
            "room_name",
            "room_profile",
            "room_description",
            "seat_count",
            "created_by",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "created_by",
            "created_at",
        ]

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)


class RoomListSerializer(serializers.ModelSerializer):

    creator_name = serializers.CharField(
        source="created_by.full_name",
        read_only=True
    )

    creator_username = serializers.CharField(
        source="created_by.username",
        read_only=True
    )

    online_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Room
        fields = [
            "id",
            "room_name",
            "room_profile",
            "room_description",
            "seat_count",
            "online_count",
            "created_by",
            "creator_name",
            "creator_username",
            "created_at",
        ]


class RoomDetailSerializer(serializers.ModelSerializer):

    members = serializers.SerializerMethodField()
    seats = serializers.SerializerMethodField()

    class Meta:
        model = Room
        fields = [
            "id",
            "room_name",
            "room_profile",
            "room_description",
            "seat_count",
            "created_by",
            "created_at",
            "members",
            "seats",
        ]

    def get_members(self, room):
        return services.get_members(room)

    def get_seats(self, room):
        # hide seats of users whose connection has gone stale
        online = {m["id"] for m in services.get_members(room)}
        return [
            seat if seat["user"] and seat["user"]["id"] in online else {**seat, "user": None}
            for seat in services.get_seats(room)
        ]

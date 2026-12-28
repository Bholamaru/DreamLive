from rest_framework import serializers
from .models import Room


class RoomCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Room
        fields = [
            "id",
            "room_name",
            "room_profile",
            "room_description",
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


from rest_framework import serializers
from .models import Room


class RoomListSerializer(serializers.ModelSerializer):

    creator_name = serializers.CharField(
        source="created_by.full_name",
        read_only=True
    )

    creator_username = serializers.CharField(
        source="created_by.username",
        read_only=True
    )

    class Meta:
        model = Room
        fields = [
            "id",
            "room_name",
            "room_profile",
            "room_description",
            "created_by",
            "creator_name",
            "creator_username",
            "created_at",
        ]
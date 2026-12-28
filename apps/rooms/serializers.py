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
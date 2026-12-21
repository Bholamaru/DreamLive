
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



from rest_framework import serializers
from apps.accounts.models import User


class PublicUserProfileSerializer(serializers.ModelSerializer):
    profile_picture = serializers.SerializerMethodField()
    bio = serializers.SerializerMethodField()
    gender = serializers.SerializerMethodField()
    interests = serializers.SerializerMethodField()
    instagram_handle = serializers.SerializerMethodField()

    followers_count = serializers.IntegerField(read_only=True)
    following_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "username",
            "profile_picture",
            "followers_count",
            "following_count",
            "bio",
            "gender",
            "interests",
            "instagram_handle",
        ]

    def get_user_profile(self, obj):
        try:
            return obj.profile
        except User.profile.RelatedObjectDoesNotExist:
            return None

    def get_profile_picture(self, obj):
        profile = self.get_user_profile(obj)

        if profile and profile.profile_picture:
            request = self.context.get("request")
            image_url = profile.profile_picture.url

            if request:
                return request.build_absolute_uri(image_url)

            return image_url

        return None

    def get_bio(self, obj):
        profile = self.get_user_profile(obj)
        return profile.bio if profile else ""

    def get_gender(self, obj):
        profile = self.get_user_profile(obj)
        return profile.gender if profile else None

    def get_interests(self, obj):
        profile = self.get_user_profile(obj)
        return profile.interests if profile else []

    def get_instagram_handle(self, obj):
        profile = self.get_user_profile(obj)
        return profile.instagram_handle if profile else ""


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


from rest_framework import serializers
from apps.accounts.models import User
from apps.profiles.models import UserProfile


# class FollowUserListSerializer(serializers.ModelSerializer):

#     full_name = serializers.CharField(
#         source="user.full_name"
#     )

#     username = serializers.CharField(
#         source="user.username"
#     )

#     profile_picture = serializers.SerializerMethodField()

#     bio = serializers.CharField(
    
#         allow_blank=True
#     )

#     instagram_handle = serializers.CharField(
        
#         allow_blank=True
#     )

#     class Meta:
#         model = UserProfile
#         fields = [
#             "user_id",
#             "full_name",
#             "username",
#             "profile_picture",
#             "bio",
#             "instagram_handle"
#         ]

#     def get_profile_picture(self, obj):

#         request = self.context.get("request")

#         if obj.profile_picture:
#             if request:
#                 return request.build_absolute_uri(
#                     obj.profile_picture.url
#                 )

#             return obj.profile_picture.url

#         return None



from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()


class FollowUserSerializer(serializers.ModelSerializer):

    user_id = serializers.IntegerField(source="id", read_only=True)
    profile_picture = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "user_id",
            "full_name",
            "username",
            "profile_picture",
        ]

    def get_profile_picture(self, obj):
        request = self.context.get("request")

        try:
            picture = obj.profile.profile_picture

            if picture:
                if request:
                    return request.build_absolute_uri(picture.url)

                return picture.url

        except (AttributeError, ValueError):
            pass

        return None


from rest_framework import serializers
from .models import Post


class CreatePostSerializer(serializers.ModelSerializer):

    class Meta:
        model = Post
        fields = [
            "id",
            "post_type",
            "media",
            "description",
            "created_at"
        ]

        read_only_fields = [
            "id",
            "created_at"
        ]

    def validate(self, attrs):

        media = attrs.get("media")
        post_type = attrs.get("post_type")

        if not media:
            raise serializers.ValidationError({
                "media": "Please upload a photo or video."
            })

        image_extensions = ["jpg", "jpeg", "png", "webp"]
        video_extensions = ["mp4", "mov", "webm"]

        extension = media.name.rsplit(".", 1)[-1].lower()

        if post_type == "photo" and extension not in image_extensions:
            raise serializers.ValidationError({
                "media": "Please upload a valid photo."
            })

        if post_type == "video" and extension not in video_extensions:
            raise serializers.ValidationError({
                "media": "Please upload a valid video."
            })

        return attrs

    def create(self, validated_data):

        return Post.objects.create(
            user=self.context["request"].user,
            **validated_data
        )

    def to_representation(self, instance):

        request = self.context.get("request")

        media_url = instance.media.url

        if request:
            media_url = request.build_absolute_uri(media_url)

        return {
            "id": instance.id,
            "user_id": instance.user_id,
            "post_type": instance.post_type,
            "media": media_url,
            "description": instance.description,
            "created_at": instance.created_at
        }


from rest_framework import serializers
from .models import Post


class PostSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    username = serializers.CharField(
        source="user.username",
        read_only=True
    )
    full_name = serializers.CharField(
        source="user.full_name",
        read_only=True
    )

    media = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            "id",
            "user_id",
            "username",
            "full_name",
            "post_type",
            "media",
            "description",
            "created_at",
        ]

    def get_media(self, obj):
        request = self.context.get("request")

        if obj.media:
            if request:
                return request.build_absolute_uri(obj.media.url)
            return obj.media.url

        return None
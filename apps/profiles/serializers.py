
from rest_framework import serializers
from apps.accounts.models import User
from .models import UserProfile


class EditProfileSerializer(serializers.ModelSerializer):

    # User model fields
    full_name = serializers.CharField(
        max_length=150,
        required=False
    )
    username = serializers.CharField(
        max_length=150,
        required=False
    )
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(
        max_length=15,
        required=False,
        allow_blank=True
    )

    # UserProfile model fields
    gender = serializers.ChoiceField(
        choices=UserProfile.GENDER_CHOICES,
        source="profile.gender",
        required=False
    )

    dob = serializers.DateField(
        source="profile.dob",
        required=False
    )

    profile_picture = serializers.ImageField(
        source="profile.profile_picture",
        required=False,
        allow_null=True
    )

    bio = serializers.CharField(
        source="profile.bio",
        max_length=500,
        required=False,
        allow_blank=True
    )

    interests = serializers.ListField(
        child=serializers.CharField(max_length=50),
        source="profile.interests",
        required=False
    )

    instagram_handle = serializers.CharField(
        source="profile.instagram_handle",
        max_length=30,
        required=False,
        allow_blank=True
    )

    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "username",
            "email",
            "phone",
            "gender",
            "dob",
            "profile_picture",
            "bio",
            "interests",
            "instagram_handle",
        ]
        read_only_fields = ["id"]

    def validate_instagram_handle(self, value):
        return value.strip().lstrip("@")

    def validate_interests(self, value):
        cleaned = list(dict.fromkeys(
            interest.strip() for interest in value
            if interest.strip()
        ))

        if len(cleaned) > 20:
            raise serializers.ValidationError(
                "You can add a maximum of 20 interests."
            )

        return cleaned

    def update(self, instance, validated_data):

        profile_data = validated_data.pop("profile", {})

        # Update User fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()

        # Update UserProfile fields
        profile = instance.profile

        for attr, value in profile_data.items():
            setattr(profile, attr, value)

        profile.save()

        return instance

    def to_representation(self, instance):
        profile = instance.profile

        return {
            "id": instance.id,
            "full_name": instance.full_name,
            "username": instance.username,
            "email": instance.email,
            "phone": instance.phone,
            "gender": profile.gender,
            "dob": profile.dob,
            "profile_picture": (
                self.context["request"].build_absolute_uri(
                    profile.profile_picture.url
                )
                if profile.profile_picture
                else None
            ),
            "bio": profile.bio,
            "interests": profile.interests,
            "instagram_handle": profile.instagram_handle,
        }



from rest_framework import serializers
from .models import UserProfile


class AllUserProfileSerializer(serializers.ModelSerializer):

    user_id = serializers.IntegerField(source="user.id", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)

    profile_picture = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            "user_id",
            "full_name",
            "username",
            "gender",
            "profile_picture",
            "bio",
            "interests",
            "instagram_handle",
        ]

    def get_profile_picture(self, obj):
        request = self.context.get("request")

        if obj.profile_picture:
            url = obj.profile_picture.url

            if request:
                return request.build_absolute_uri(url)

            return url

        return None

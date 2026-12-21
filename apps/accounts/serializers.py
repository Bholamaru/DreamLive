from django.db import transaction
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.accounts.models import User
from apps.profiles.models import UserProfile


class UserRegistrationSerializer(serializers.ModelSerializer):

    gender = serializers.ChoiceField(
        choices=UserProfile.GENDER_CHOICES
    )

    dob = serializers.DateField()

    profile_picture = serializers.ImageField(
        required=False,
        allow_null=True
    )

    password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )

    confirm_password = serializers.CharField(
        write_only=True
    )

    class Meta:
        model = User

        fields = [
            "id",
            "full_name",
            "username",
            "gender",
            "dob",
            "phone",
            "email",
            "profile_picture",
            "password",
            "confirm_password",
        ]

        read_only_fields = ["id"]

    def validate(self, attrs):

        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "Passwords do not match."
            })

        if attrs["dob"] >= __import__("datetime").date.today():
            raise serializers.ValidationError({
                "dob": "Date of birth must be in the past."
            })

        return attrs

    @transaction.atomic
    def create(self, validated_data):

        validated_data.pop("confirm_password")

        gender = validated_data.pop("gender")
        dob = validated_data.pop("dob")
        profile_picture = validated_data.pop(
            "profile_picture",
            None
        )

        password = validated_data.pop("password")

        user = User.objects.create_user(
            password=password,
            **validated_data
        )

        UserProfile.objects.create(
            user=user,
            gender=gender,
            dob=dob,
            profile_picture=profile_picture
        )

        return user


from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer
)


class UserLoginSerializer(TokenObtainPairSerializer):

    def validate(self, attrs):

        # Allow either username or name as login input.
        if "username" not in attrs and "name" in self.initial_data:
            attrs["username"] = self.initial_data["name"]

        data = super().validate(attrs)

        user = self.user

        data["message"] = "Login successful"

        data["user"] = {
            "id": user.id,
            "name": user.full_name,
            "username": user.username,
            "email": user.email,
            "phone": user.phone,
        }

        return data


class ForgotPasswordSerializer(serializers.Serializer):

    email = serializers.EmailField(required=True)


from django.contrib.auth.password_validation import validate_password
class ResetPasswordSerializer(serializers.Serializer):
    uid = serializers.CharField(required=True)
    token = serializers.CharField(required=True)

    new_password = serializers.CharField(
        write_only=True,
        required=True
    )

    confirm_password = serializers.CharField(
        write_only=True,
        required=True
    )

    def validate(self, attrs):

        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "Passwords do not match."
            })

        user = self.context.get("user")

        validate_password(
            attrs["new_password"],
            user=user
        )

        return attrs

from rest_framework import serializers


class ForgotPasswordOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()


class VerifyPasswordOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.RegexField(
        regex=r"^\d{6}$",
        error_messages={
            "invalid": "OTP must be exactly 6 digits."
        }
    )


class ResetPasswordWithOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    reset_token = serializers.CharField()
    new_password = serializers.CharField(
        write_only=True,
        min_length=8
    )
    confirm_password = serializers.CharField(
        write_only=True
    )

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "Passwords do not match."
            })

        return attrs
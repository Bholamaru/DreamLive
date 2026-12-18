from django.shortcuts import render

# Create your views here.
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

from rest_framework_simplejwt.views import TokenObtainPairView
from django.conf import settings
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import (
    urlsafe_base64_encode,
    urlsafe_base64_decode
)
from django.utils.encoding import force_bytes, force_str
from urllib.parse import urlencode

from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from apps.accounts.models import User

from .serializers import *



class UserRegisterAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = UserRegistrationSerializer(
            data=request.data
        )

        if serializer.is_valid():

            user = serializer.save()

            return Response({
                "success": True,
                "message": "Registration successful",

                "user": {
                    "id": user.id,
                    "full_name": user.full_name,
                    "username": user.username,
                    "email": user.email,
                    "phone": user.phone,
                }

            }, status=status.HTTP_201_CREATED)

        return Response({
            "success": False,
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class UserLoginAPIView(TokenObtainPairView):
    permission_classes = [AllowAny]
    serializer_class = UserLoginSerializer


class ForgotPasswordAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = ForgotPasswordSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        email = serializer.validated_data["email"]

        user = User.objects.filter(
            email__iexact=email
        ).first()

        # Don't reveal whether an account exists.
        if user and user.is_active:

            uid = urlsafe_base64_encode(
                force_bytes(user.pk)
            )

            token = default_token_generator.make_token(
                user
            )

            query = urlencode({
                "uid": uid,
                "token": token
            })

            reset_link = (
                f"{settings.FRONTEND_URL.rstrip('/')}"
                f"/reset-password?{query}"
            )

            subject = "DreamLive Password Reset"

            message = f"""
Hello {user.full_name},

We received a request to reset your DreamLive password.

Click the link below to create a new password:

{reset_link}

If you did not request this password reset,
please ignore this email.

DreamLive Team
"""

            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False
            )

        return Response({
            "success": True,
            "message": (
                "If an account exists for this email, "
                "a password reset link has been sent."
            )
        }, status=status.HTTP_200_OK)


class ResetPasswordAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = ResetPasswordSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response({
                "success": False,
                "errors": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        uid = serializer.validated_data["uid"]
        token = serializer.validated_data["token"]

        try:
            user_id = force_str(
                urlsafe_base64_decode(uid)
            )

            user = User.objects.get(
                pk=user_id,
                is_active=True
            )

        except (
            TypeError,
            ValueError,
            OverflowError,
            User.DoesNotExist
        ):
            return Response({
                "success": False,
                "message": "Invalid or expired reset link."
            }, status=status.HTTP_400_BAD_REQUEST)

        if not default_token_generator.check_token(
            user,
            token
        ):
            return Response({
                "success": False,
                "message": "Invalid or expired reset link."
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validate password against this particular user.
        password_serializer = ResetPasswordSerializer(
            data=request.data,
            context={"user": user}
        )

        if not password_serializer.is_valid():
            return Response({
                "success": False,
                "errors": password_serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(
            password_serializer.validated_data["new_password"]
        )

        user.save(update_fields=["password"])

        return Response({
            "success": True,
            "message": "Password reset successfully. Please login with your new password."
        }, status=status.HTTP_200_OK)
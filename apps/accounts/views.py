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
import secrets

from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from .models import *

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


# class ForgotPasswordAPIView(APIView):

#     permission_classes = [AllowAny]

#     def post(self, request):

#         serializer = ForgotPasswordSerializer(
#             data=request.data
#         )

#         if not serializer.is_valid():
#             return Response(
#                 serializer.errors,
#                 status=status.HTTP_400_BAD_REQUEST
#             )

#         email = serializer.validated_data["email"]

#         user = User.objects.filter(
#             email__iexact=email
#         ).first()

#         # Don't reveal whether an account exists.
#         if user and user.is_active:

#             uid = urlsafe_base64_encode(
#                 force_bytes(user.pk)
#             )

#             token = default_token_generator.make_token(
#                 user
#             )

#             query = urlencode({
#                 "uid": uid,
#                 "token": token
#             })

#             reset_link = (
#                 f"{settings.FRONTEND_URL.rstrip('/')}"
#                 f"/reset-password?{query}"
#             )

#             subject = "DreamLive Password Reset"

#             message = f"""
# Hello {user.full_name},

# We received a request to reset your DreamLive password.

# Click the link below to create a new password:

# {reset_link}

# If you did not request this password reset,
# please ignore this email.

# DreamLive Team
# """

#             send_mail(
#                 subject=subject,
#                 message=message,
#                 from_email=settings.DEFAULT_FROM_EMAIL,
#                 recipient_list=[user.email],
#                 fail_silently=False
#             )

#         return Response({
#             "success": True,
#             "message": (
#                 "If an account exists for this email, "
#                 "a password reset link has been sent."
#             )
#         }, status=status.HTTP_200_OK)


# class ResetPasswordAPIView(APIView):

#     permission_classes = [AllowAny]

#     def post(self, request):

#         serializer = ResetPasswordSerializer(
#             data=request.data
#         )

#         if not serializer.is_valid():
#             return Response({
#                 "success": False,
#                 "errors": serializer.errors
#             }, status=status.HTTP_400_BAD_REQUEST)

#         uid = serializer.validated_data["uid"]
#         token = serializer.validated_data["token"]

#         try:
#             user_id = force_str(
#                 urlsafe_base64_decode(uid)
#             )

#             user = User.objects.get(
#                 pk=user_id,
#                 is_active=True
#             )

#         except (
#             TypeError,
#             ValueError,
#             OverflowError,
#             User.DoesNotExist
#         ):
#             return Response({
#                 "success": False,
#                 "message": "Invalid or expired reset link."
#             }, status=status.HTTP_400_BAD_REQUEST)

#         if not default_token_generator.check_token(
#             user,
#             token
#         ):
#             return Response({
#                 "success": False,
#                 "message": "Invalid or expired reset link."
#             }, status=status.HTTP_400_BAD_REQUEST)

#         # Validate password against this particular user.
#         password_serializer = ResetPasswordSerializer(
#             data=request.data,
#             context={"user": user}
#         )

#         if not password_serializer.is_valid():
#             return Response({
#                 "success": False,
#                 "errors": password_serializer.errors
#             }, status=status.HTTP_400_BAD_REQUEST)

#         user.set_password(
#             password_serializer.validated_data["new_password"]
#         )

#         user.save(update_fields=["password"])

#         return Response({
#             "success": True,
#             "message": "Password reset successfully. Please login with your new password."
#         }, status=status.HTTP_200_OK)




class ForgotPasswordAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = ForgotPasswordOTPSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        email = serializer.validated_data["email"]

        user = User.objects.filter(
            email__iexact=email,
            is_active=True
        ).first()

        # Generic response prevents account enumeration.
        success_response = {
            "success": True,
            "message": "If an account exists for this email, an OTP has been sent."
        }

        if not user:
            return Response(success_response, status=status.HTTP_200_OK)

        latest_otp = PasswordResetOTP.objects.filter(
            user=user,
            consumed_at__isnull=True
        ).order_by("-created_at").first()

        # Resend cooldown: 60 seconds.
        if latest_otp and latest_otp.created_at > timezone.now() - timedelta(seconds=60):
            return Response(success_response, status=status.HTTP_200_OK)

        otp = str(secrets.randbelow(900000) + 100000)

        PasswordResetOTP.objects.filter(
            user=user,
            consumed_at__isnull=True
        ).update(consumed_at=timezone.now())

        PasswordResetOTP.objects.create(
            user=user,
            otp_hash=make_password(otp),
            expires_at=timezone.now() + timedelta(minutes=5)
        )

        subject = "DreamLive Password Reset OTP"

        message = f"""
Hello {user.full_name},

Your DreamLive password reset OTP is:

{otp}

This OTP is valid for 5 minutes.

Do not share this OTP with anyone.

DreamLive Team
"""

        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False
        )

        return Response(success_response, status=status.HTTP_200_OK)

class VerifyPasswordOTPAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = VerifyPasswordOTPSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        email = serializer.validated_data["email"]
        otp = serializer.validated_data["otp"]

        with transaction.atomic():

            user = User.objects.filter(
                email__iexact=email,
                is_active=True
            ).first()

            if not user:
                return Response({
                    "success": False,
                    "message": "Invalid or expired OTP."
                }, status=status.HTTP_400_BAD_REQUEST)

            otp_record = PasswordResetOTP.objects.filter(
                user=user,
                consumed_at__isnull=True
            ).order_by("-created_at").first()

            if (
                not otp_record
                or otp_record.expires_at <= timezone.now()
                or otp_record.attempts >= 5
            ):
                return Response({
                    "success": False,
                    "message": "Invalid or expired OTP."
                }, status=status.HTTP_400_BAD_REQUEST)

            if not check_password(otp, otp_record.otp_hash):

                otp_record.attempts += 1
                otp_record.save(update_fields=["attempts"])

                return Response({
                    "success": False,
                    "message": "Incorrect OTP."
                }, status=status.HTTP_400_BAD_REQUEST)

            # Generate a temporary reset token after OTP verification.
            reset_token = secrets.token_urlsafe(32)

            otp_record.is_verified = True
            otp_record.reset_token_hash = make_password(reset_token)

            otp_record.save(update_fields=[
                "is_verified",
                "reset_token_hash"
            ])

        return Response({
            "success": True,
            "message": "OTP verified successfully.",
            "reset_token": reset_token
        }, status=status.HTTP_200_OK)

class ResetPasswordAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = ResetPasswordWithOTPSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response({
                "success": False,
                "errors": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data["email"]
        reset_token = serializer.validated_data["reset_token"]
        new_password = serializer.validated_data["new_password"]

        with transaction.atomic():

            user = User.objects.filter(
                email__iexact=email,
                is_active=True
            ).first()

            if not user:
                return Response({
                    "success": False,
                    "message": "Invalid or expired reset session."
                }, status=status.HTTP_400_BAD_REQUEST)

            otp_record = PasswordResetOTP.objects.select_for_update().filter(
                user=user,
                is_verified=True,
                consumed_at__isnull=True
            ).order_by("-created_at").first()

            if (
                not otp_record
                or otp_record.expires_at <= timezone.now()
                or not otp_record.reset_token_hash
                or not check_password(
                    reset_token,
                    otp_record.reset_token_hash
                )
            ):
                return Response({
                    "success": False,
                    "message": "Invalid or expired reset session."
                }, status=status.HTTP_400_BAD_REQUEST)

            # Apply Django's configured password validators.
            try:
                validate_password(new_password, user=user)
            except DjangoValidationError as error:
                return Response({
                    "success": False,
                    "errors": {
                        "new_password": error.messages
                    }
                }, status=status.HTTP_400_BAD_REQUEST)

            user.set_password(new_password)
            user.save(update_fields=["password"])

            # Mark all outstanding reset sessions as consumed.
            PasswordResetOTP.objects.filter(
                user=user,
                consumed_at__isnull=True
            ).update(
                consumed_at=timezone.now(),
                reset_token_hash=None
            )

        return Response({
            "success": True,
            "message": "Password reset successfully. Please login with your new password."
        }, status=status.HTTP_200_OK)
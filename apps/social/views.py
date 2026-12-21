from django.shortcuts import render

# Create your views here.

from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from rest_framework.generics import ListAPIView

from apps.accounts.models import User
from .models import FollowRequest
from .serializers import FollowRequestSerializer


# 1. Send Follow Request
class SendFollowRequestAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, user_id):

        sender = request.user

        recipient = get_object_or_404(
            User,
            id=user_id,
            is_active=True
        )

        if sender.id == recipient.id:
            return Response({
                "success": False,
                "message": "You cannot follow yourself."
            }, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():

            follow_request, created = (
                FollowRequest.objects.get_or_create(
                    requester=sender,
                    recipient=recipient,
                    defaults={"status": "pending"}
                )
            )

            if not created:

                if follow_request.status == "accepted":
                    return Response({
                        "success": False,
                        "message": "You are already following this user."
                    }, status=status.HTTP_400_BAD_REQUEST)

                if follow_request.status == "pending":
                    return Response({
                        "success": False,
                        "message": "Follow request already sent."
                    }, status=status.HTTP_400_BAD_REQUEST)

                # Allow resending after rejection
                follow_request.status = "pending"
                follow_request.save(update_fields=[
                    "status", "updated_at"
                ])

        return Response({
            "success": True,
            "message": "Follow request sent successfully.",
            "request_id": follow_request.id,
            "status": follow_request.status
        }, status=status.HTTP_201_CREATED)


# 2. Get Received Follow Requests
class ReceivedFollowRequestsAPIView(ListAPIView):

    permission_classes = [IsAuthenticated]
    serializer_class = FollowRequestSerializer

    def get_queryset(self):

        return (
            FollowRequest.objects
            .filter(
                recipient=self.request.user,
                status="pending",
                requester__is_active=True
            )
            .select_related("requester", "recipient")
            .order_by("-created_at")
        )


# 3. Accept Follow Request
class AcceptFollowRequestAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, request_id):

        with transaction.atomic():

            follow_request = get_object_or_404(
                FollowRequest.objects.select_for_update(),
                id=request_id,
                recipient=request.user
            )

            if follow_request.status != "pending":
                return Response({
                    "success": False,
                    "message": "This request is no longer pending."
                }, status=status.HTTP_400_BAD_REQUEST)

            follow_request.status = "accepted"

            follow_request.save(update_fields=[
                "status", "updated_at"
            ])

        return Response({
            "success": True,
            "message": "Follow request accepted.",
            "status": "accepted"
        }, status=status.HTTP_200_OK)


# 4. Reject Follow Request
class RejectFollowRequestAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, request_id):

        with transaction.atomic():

            follow_request = get_object_or_404(
                FollowRequest.objects.select_for_update(),
                id=request_id,
                recipient=request.user
            )

            if follow_request.status != "pending":
                return Response({
                    "success": False,
                    "message": "This request is no longer pending."
                }, status=status.HTTP_400_BAD_REQUEST)

            follow_request.status = "rejected"

            follow_request.save(update_fields=[
                "status", "updated_at"
            ])

        return Response({
            "success": True,
            "message": "Follow request rejected.",
            "status": "rejected"
        }, status=status.HTTP_200_OK)


# 5. Get Follower and Following Counts
class FollowStatsAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):

        target_user = get_object_or_404(
            User,
            id=user_id,
            is_active=True
        )

        counts = FollowRequest.objects.filter(
            status="accepted"
        ).aggregate(
            followers_count=Count(
                "id",
                filter=Q(recipient=target_user)
            ),
            following_count=Count(
                "id",
                filter=Q(requester=target_user)
            )
        )

        return Response({
            "success": True,
            "user_id": target_user.id,
            "followers_count": counts["followers_count"],
            "following_count": counts["following_count"]
        }, status=status.HTTP_200_OK)





from django.db.models import Count, Q
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.accounts.models import User
from .models import FollowRequest
from .serializers import PublicUserProfileSerializer


class UserPublicProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):

        user = get_object_or_404(
            User.objects.filter(is_active=True)
            .select_related("profile")
            .annotate(
                followers_count=Count(
                    "received_follow_requests",
                    filter=Q(
                        received_follow_requests__status="accepted"
                    ),
                    distinct=True
                ),
                following_count=Count(
                    "sent_follow_requests",
                    filter=Q(
                        sent_follow_requests__status="accepted"
                    ),
                    distinct=True
                )
            ),
            id=user_id
        )

        serializer = PublicUserProfileSerializer(
            user,
            context={"request": request}
        )

        return Response({
            "success": True,
            "message": "User profile fetched successfully.",
            "user": serializer.data
        })

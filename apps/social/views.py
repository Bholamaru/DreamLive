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


from django.shortcuts import get_object_or_404
from django.db.models import Q

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from apps.accounts.models import User
from apps.profiles.models import UserProfile

from .models import FollowRequest
# from .serializers import FollowUserListSerializer


# class UserFollowersAPIView(APIView):

#     permission_classes = [IsAuthenticated]

#     def get(self, request, user_id):

#         target_user = get_object_or_404(
#             User,
#             id=user_id,
#             is_active=True
#         )

#         follower_ids = FollowRequest.objects.filter(
#             recipient=target_user,
#             status="accepted",
#             requester__is_active=True
#         ).values_list(
#             "requester_id",
#             flat=True
#         )

#         profiles = UserProfile.objects.filter(
#             user_id__in=follower_ids
#         ).select_related(
#             "user"
#         ).order_by(
#             "-created_at"
#         )

#         serializer = FollowUserListSerializer(
#             profiles,
#             many=True,
#             context={"request": request}
#         )

#         return Response({
#             "success": True,
#             "user_id": target_user.id,
#             "followers_count": profiles.count(),
#             "followers": serializer.data
#         }, status=status.HTTP_200_OK)


# class UserFollowingAPIView(APIView):

#     permission_classes = [IsAuthenticated]

#     def get(self, request, user_id):

#         target_user = get_object_or_404(
#             User,
#             id=user_id,
#             is_active=True
#         )

#         following_ids = FollowRequest.objects.filter(
#             requester=target_user,
#             status="accepted",
#             recipient__is_active=True
#         ).values_list(
#             "recipient_id",
#             flat=True
#         )

#         profiles = UserProfile.objects.filter(
#             user_id__in=following_ids
#         ).select_related(
#             "user"
#         ).order_by(
#             "-created_at"
#         )

#         serializer = FollowUserListSerializer(
#             profiles,
#             many=True,
#             context={"request": request}
#         )

#         return Response({
#             "success": True,
#             "user_id": target_user.id,
#             "following_count": profiles.count(),
#             "following": serializer.data
#         }, status=status.HTTP_200_OK)



from django.contrib.auth import get_user_model
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .serializers import FollowUserSerializer

User = get_user_model()


class UserFollowingAPIView(generics.ListAPIView):
    serializer_class = FollowUserSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user_id = self.kwargs["user_id"]

        return User.objects.filter(
            received_follow_requests__requester_id=user_id,
            received_follow_requests__status="accepted"
        ).distinct()


class UserFollowersAPIView(generics.ListAPIView):
    serializer_class = FollowUserSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user_id = self.kwargs["user_id"]

        return User.objects.filter(
            sent_follow_requests__recipient_id=user_id,
            sent_follow_requests__status="accepted"
        ).distinct()

from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import (
    MultiPartParser,
    FormParser
)

from .models import Post
from .serializers import CreatePostSerializer


class CreatePostAPIView(generics.CreateAPIView):

    queryset = Post.objects.all()

    serializer_class = CreatePostSerializer

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser
    ]



from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from .models import Post
from .serializers import PostSerializer


class PostListAPIView(generics.ListAPIView):
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Post.objects
            .select_related("user")
            .order_by("-created_at")
        )

class UserPostListAPIView(generics.ListAPIView):
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user_id = self.kwargs["user_id"]

        return (
            Post.objects
            .filter(user_id=user_id)
            .select_related("user")
            .order_by("-created_at")
        )
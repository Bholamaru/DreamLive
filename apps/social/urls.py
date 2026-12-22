
from django.urls import path

from .views import *

urlpatterns = [

    # Send follow request
    path("follow/<int:user_id>/",SendFollowRequestAPIView.as_view(),name="send-follow-request"),

    # Received pending requests
    path("follow-requests/",ReceivedFollowRequestsAPIView.as_view(),name="received-follow-requests"),

    # Accept request
    path("follow-requests/<int:request_id>/accept/",AcceptFollowRequestAPIView.as_view(),name="accept-follow-request"),

    # Reject request
    path("follow-requests/<int:request_id>/reject/",RejectFollowRequestAPIView.as_view(),name="reject-follow-request"),

    # Followers and following counts
    path("follow-stats/<int:user_id>/",FollowStatsAPIView.as_view(),name="follow-stats"),
    path("users/<int:user_id>/",UserPublicProfileAPIView.as_view(),name="user-public-profile"),
    path("users/<int:user_id>/followers/",UserFollowersAPIView.as_view(),name="user-followers"),
    path("users/<int:user_id>/following/",UserFollowingAPIView.as_view(),name="user-following"),

    path("posts/create/",CreatePostAPIView.as_view(),name="create-post"),
    path("posts/",PostListAPIView.as_view(),name="all-posts"),
    path("users/<int:user_id>/posts/",UserPostListAPIView.as_view(),name="user-posts"),

]

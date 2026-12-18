
from django.urls import path
from .views import EditProfileAPIView
from .views import *
urlpatterns = [
    path("profile/", EditProfileAPIView.as_view(), name="edit-profile"),
    path("users/",AllUserProfilesAPIView.as_view(),name="all-user-profiles"),
]

from django.urls import path
from .views import CreateRoomAPIView
from .views import *

urlpatterns = [
    path("create/",CreateRoomAPIView.as_view(),name="create-room"),
    path("all/",GetAllRoomsAPIView.as_view(),name="get-all-rooms"),
]
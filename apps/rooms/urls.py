from django.urls import path

from .views import CreateRoomAPIView, GetAllRoomsAPIView, RoomDetailAPIView

urlpatterns = [
    path("create/", CreateRoomAPIView.as_view(), name="create-room"),
    path("all/", GetAllRoomsAPIView.as_view(), name="get-all-rooms"),
    path("<int:pk>/", RoomDetailAPIView.as_view(), name="room-detail"),
]

from django.urls import path
from .views import *
from .views import CreateRoomAPIView, GetAllRoomsAPIView, RoomDetailAPIView

urlpatterns = [
    path("create/", CreateRoomAPIView.as_view(), name="create-room"),
    path("all/", GetAllRoomsAPIView.as_view(), name="get-all-rooms"),
    path("<int:pk>/", RoomDetailAPIView.as_view(), name="room-detail"),
    path("gift/list/", GiftListAPIView.as_view()),
    path("send/gift/", SendGiftAPIView.as_view(), name="send-gift-user-to-user"),
    path("sent/", SentGiftHistoryAPIView.as_view()),
    path("received/gift/", ReceivedGiftHistoryAPIView.as_view(),name='received-gifts'),
]

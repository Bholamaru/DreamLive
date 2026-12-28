from django.urls import path
from .views import CreateRoomAPIView


urlpatterns = [
    path("create/",CreateRoomAPIView.as_view(),name="create-room"),
]
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import generics
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated

from . import services
from .models import Room
from .serializers import (
    RoomCreateSerializer,
    RoomDetailSerializer,
    RoomListSerializer,
)


class CreateRoomAPIView(generics.CreateAPIView):

    queryset = Room.objects.all()
    serializer_class = RoomCreateSerializer

    permission_classes = [IsAuthenticated]

    parser_classes = [MultiPartParser, FormParser]


class GetAllRoomsAPIView(generics.ListAPIView):

    serializer_class = RoomListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        since = timezone.now() - services.STALE_AFTER
        return Room.objects.select_related(
            "created_by"
        ).annotate(
            online_count=Count(
                "connections__user",
                filter=Q(connections__last_seen__gte=since),
                distinct=True,
            )
        ).order_by("-created_at")


class RoomDetailAPIView(generics.RetrieveAPIView):

    queryset = Room.objects.all()
    serializer_class = RoomDetailSerializer
    permission_classes = [IsAuthenticated]

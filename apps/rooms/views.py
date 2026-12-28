from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser

from .models import Room
from .serializers import RoomCreateSerializer


class CreateRoomAPIView(generics.CreateAPIView):

    queryset = Room.objects.all()
    serializer_class = RoomCreateSerializer

    permission_classes = [IsAuthenticated]

    parser_classes = [MultiPartParser, FormParser]



from .models import Room
from .serializers import RoomListSerializer


class GetAllRoomsAPIView(generics.ListAPIView):

    serializer_class = RoomListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Room.objects.select_related(
            "created_by"
        ).order_by("-created_at")
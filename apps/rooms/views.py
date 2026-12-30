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



from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Gift, GiftTransaction
from .serializers import GiftSerializer, SendGiftSerializer


class GiftListAPIView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = GiftSerializer

    def get_queryset(self):
        return Gift.objects.all()


class SendGiftAPIView(generics.CreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SendGiftSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transaction = serializer.save()

        return Response({
            "message": "Gift sent successfully.",
            "data": {
                "id": transaction.id,
                "sender_id": transaction.sender_id,
                "receiver_id": transaction.receiver_id,
                "gift_id": transaction.gift_id,
                "gift_name": transaction.gift.name,
                "sent_at": transaction.sent_at
            }
        }, status=201)


class SentGiftHistoryAPIView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SendGiftSerializer

    def get_queryset(self):
        return GiftTransaction.objects.filter(
            sender=self.request.user
        ).select_related("gift", "receiver")


class ReceivedGiftHistoryAPIView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = SendGiftSerializer

    def get_queryset(self):
        return GiftTransaction.objects.filter(
            receiver=self.request.user
        ).select_related("gift", "sender")
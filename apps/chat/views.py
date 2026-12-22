from django.db.models import Count, OuterRef, Q, Subquery
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .models import Conversation, Message
from .serializers import MessageSerializer


def error_response(error):
    code = 404 if str(error) == "User not found." else 400
    return Response({"success": False, "message": str(error)}, status=code)


def picture_url(user, request):
    profile = getattr(user, "profile", None)
    if profile and profile.profile_picture:
        return request.build_absolute_uri(profile.profile_picture.url)
    return None


class ConversationListAPIView(ListAPIView):
    """Inbox: my chats, newest first, with last message and unread count."""

    permission_classes = [IsAuthenticated]
    filter_backends = []

    def get_queryset(self):
        me = self.request.user
        latest = Message.objects.filter(conversation=OuterRef("pk")).order_by("-id")
        return (
            Conversation.objects
            .filter(Q(user_low=me) | Q(user_high=me), last_message_at__isnull=False)
            .select_related("user_low__profile", "user_high__profile")
            .annotate(
                last_text=Subquery(latest.values("text")[:1]),
                last_sender_id=Subquery(latest.values("sender_id")[:1]),
                unread_count=Count(
                    "messages",
                    filter=Q(messages__read_at__isnull=True) & ~Q(messages__sender=me),
                ),
            )
            .order_by("-last_message_at", "-id")
        )

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.get_queryset())
        data = []
        for conversation in page:
            other = conversation.other_user(request.user)
            data.append({
                "conversation_id": conversation.id,
                "user": {
                    "user_id": other.id,
                    "username": other.username,
                    "full_name": other.full_name,
                    "profile_picture": picture_url(other, request),
                },
                "last_message": {
                    "text": conversation.last_text,
                    "sender_id": conversation.last_sender_id,
                    "created_at": conversation.last_message_at,
                },
                "unread_count": conversation.unread_count,
            })
        return self.get_paginated_response(data)


class MessageListCreateAPIView(ListAPIView):
    """GET: history with one user, newest first. POST: send a message."""

    permission_classes = [IsAuthenticated]
    serializer_class = MessageSerializer
    filter_backends = []

    def get(self, request, *args, **kwargs):
        try:
            self.other = services.get_recipient(request.user, kwargs["user_id"])
        except services.ChatError as error:
            return error_response(error)
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        conversation = services.find_conversation(self.request.user, self.other)
        if conversation is None:
            return Message.objects.none()
        return conversation.messages.order_by("-id")

    def post(self, request, user_id):
        body = request.data if hasattr(request.data, "get") else {}
        try:
            data = services.send_message(request.user, user_id, body.get("text"))
        except services.ChatError as error:
            return error_response(error)
        return Response({"success": True, "data": data}, status=status.HTTP_201_CREATED)


class MarkReadAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, user_id):
        try:
            count = services.mark_read(request.user, user_id)
        except services.ChatError as error:
            return error_response(error)
        return Response({"success": True, "marked_read": count})

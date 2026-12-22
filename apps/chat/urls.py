from django.urls import path

from .views import ConversationListAPIView, MarkReadAPIView, MessageListCreateAPIView

urlpatterns = [
    path("conversations/", ConversationListAPIView.as_view(), name="chat-conversations"),
    path("users/<int:user_id>/messages/", MessageListCreateAPIView.as_view(), name="chat-messages"),
    path("users/<int:user_id>/read/", MarkReadAPIView.as_view(), name="chat-read"),
]

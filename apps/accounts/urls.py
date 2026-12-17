from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    UserRegisterAPIView,
    UserLoginAPIView
)

urlpatterns = [
    path("register/", UserRegisterAPIView.as_view()),
    path("login/", UserLoginAPIView.as_view()),

    path(
        "token/refresh/",
        TokenRefreshView.as_view(),
        name="token_refresh"
    ),
]
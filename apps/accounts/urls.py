from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . views import *


urlpatterns = [
    path("register/", UserRegisterAPIView.as_view()),
    path("login/", UserLoginAPIView.as_view()),

    path(
        "token/refresh/",
        TokenRefreshView.as_view(),
        name="token_refresh"
    ),
    #  path(
    #     "forgot-password/",
    #     ForgotPasswordAPIView.as_view(),
    #     name="forgot_password"
    # ),

    # path(
    #     "reset-password/",
    #     ResetPasswordAPIView.as_view(),
    #     name="reset_password"
    # ),

    path(
        "forgot-password/",
        ForgotPasswordAPIView.as_view(),
        name="forgot-password"
    ),

    path(
        "verify-reset-otp/",
        VerifyPasswordOTPAPIView.as_view(),
        name="verify-reset-otp"
    ),

    path(
        "reset-password/",
        ResetPasswordAPIView.as_view(),
        name="reset-password"
    ),
]
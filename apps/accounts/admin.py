from django.contrib import admin

# Register your models here.
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    list_display = (
        "id",
        "username",
        "full_name",
        "email",
        "phone",
        "is_active",
        "is_email_verified",
        "is_phone_verified",
    )

    search_fields = (
        "username",
        "full_name",
        "email",
        "phone",
    )
from django.contrib import admin

from .models import Room, RoomConnection, RoomMessage, RoomSeat,Gift

admin.site.register(Room)
admin.site.register(RoomConnection)
admin.site.register(RoomSeat)
admin.site.register(RoomMessage)


@admin.register(Gift)
class GiftAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "created_at")
    search_fields = ("name", "description")
    ordering = ("-created_at",)
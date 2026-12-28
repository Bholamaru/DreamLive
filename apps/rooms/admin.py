from django.contrib import admin

from .models import Room, RoomConnection, RoomMessage, RoomSeat

admin.site.register(Room)
admin.site.register(RoomConnection)
admin.site.register(RoomSeat)
admin.site.register(RoomMessage)

from django.contrib import admin

from .models import Capture, Conversation, Message, UsageDay


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "owner", "created_at")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("conversation", "role", "created_at")
    list_filter = ("role",)


@admin.register(Capture)
class CaptureAdmin(admin.ModelAdmin):
    list_display = ("source", "inbox_path", "created_at")
    list_filter = ("source",)


@admin.register(UsageDay)
class UsageDayAdmin(admin.ModelAdmin):
    list_display = ("day", "count")

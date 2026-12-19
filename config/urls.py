"""URL configuration for the second-brain project."""

from django.contrib import admin
from django.urls import include, path

from assistant import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", views.chat, name="chat"),
    path("new/", views.new_chat, name="new_chat"),
]

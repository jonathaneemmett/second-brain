"""URL configuration for the second-brain project."""

from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from assistant import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", auth_views.LoginView.as_view(), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", views.chat, name="chat"),
    path("new/", views.new_chat, name="new_chat"),
]

from django.urls import path

from . import views

app_name = "gallery"

urlpatterns = [
    path("", views.index, name="index"),
    path("barchasi/", views.photos, name="photos"),
    path("<slug:slug>/", views.album_detail, name="album_detail"),
]

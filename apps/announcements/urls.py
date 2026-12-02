from django.urls import path

from . import views

app_name = "announcements"

urlpatterns = [
    path("", views.index, name="index"),
    path("kategoriya/<slug:slug>/", views.category, name="category"),
    path("<slug:slug>/", views.detail, name="detail"),
]

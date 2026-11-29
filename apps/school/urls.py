from django.urls import path

from . import views

app_name = "school"

urlpatterns = [
    path("", views.index, name="index"),
    path("talim/", views.education, name="education"),
    path("talim/<slug:slug>/", views.direction_detail, name="direction_detail"),
    path("faktlar/", views.facts, name="facts"),
]

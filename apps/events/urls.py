from django.urls import path

from . import views

app_name = "events"

urlpatterns = [
    path("", views.index, name="index"),
    path("arxiv/", views.archive, name="archive"),
    path("<slug:slug>/", views.detail, name="detail"),
]

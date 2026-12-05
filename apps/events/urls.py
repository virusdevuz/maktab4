from django.urls import path

from . import views

app_name = "events"

urlpatterns = [
    path("", views.index, name="index"),
    path("arxiv/", views.archive, name="archive"),
    path("kalendar/", views.calendar_view, name="calendar"),
    path("eksport.ics", views.ics, name="ics"),
    path("<slug:slug>/", views.detail, name="detail"),
]

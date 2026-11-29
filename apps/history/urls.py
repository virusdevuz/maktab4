from django.urls import path

from . import views

app_name = "history"

urlpatterns = [
    path("", views.index, name="index"),
    path("vaqt-chizigi/", views.timeline, name="timeline"),
    path("davr/<slug:slug>/", views.period_detail, name="period_detail"),
    path("voqea/<slug:slug>/", views.event_detail, name="event_detail"),
]

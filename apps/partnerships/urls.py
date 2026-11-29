from django.urls import path

from . import views

app_name = "partnerships"

urlpatterns = [
    path("", views.index, name="index"),
    path("loyihalar/", views.projects, name="projects"),
    path("loyiha/<slug:slug>/", views.project_detail, name="project_detail"),
    path("hamkor/<slug:slug>/", views.detail, name="detail"),
]

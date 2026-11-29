from django.urls import path

from . import views

app_name = "news"

urlpatterns = [
    path("", views.index, name="index"),
    path("arxiv/", views.archive, name="archive"),
    path("kategoriya/<slug:slug>/", views.category, name="category"),
    path("teg/<slug:slug>/", views.tag, name="tag"),
    path("<slug:slug>/", views.detail, name="detail"),
]

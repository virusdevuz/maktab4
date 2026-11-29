from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("maxfiylik/", views.privacy, name="privacy"),
    path("qulaylik/", views.accessibility, name="accessibility"),
    path("sayt-xaritasi/", views.site_map, name="site_map"),
    path("db-media/<path:name>", views.db_media, name="db_media"),
]

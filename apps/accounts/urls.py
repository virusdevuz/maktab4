from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("kirish/", views.SchoolLoginView.as_view(), name="login"),
    path("royxatdan-otish/", views.RegisterView.as_view(), name="register"),
    path("chiqish/", views.SchoolLogoutView.as_view(), name="logout"),
    path("profil/", views.profile, name="profile"),
    path("avatar/<int:pk>/", views.avatar, name="avatar"),
    path("parol-esdan-chiqdi/", views.password_help, name="password_help"),
    path("parol/", views.SchoolPasswordChangeView.as_view(), name="password_change"),
    path(
        "parol/tayyor/",
        auth_views.PasswordChangeDoneView.as_view(template_name="accounts/password_change_done.html"),
        name="password_change_done",
    ),
]

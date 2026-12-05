from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views
from .forms import SchoolPasswordResetForm, SchoolSetPasswordForm

app_name = "accounts"

urlpatterns = [
    path("kirish/", views.SchoolLoginView.as_view(), name="login"),
    path("royxatdan-otish/", views.RegisterView.as_view(), name="register"),
    path("chiqish/", views.SchoolLogoutView.as_view(), name="logout"),
    path("profil/", views.profile, name="profile"),
    path("profil/sessiyalar/chiqish/", views.revoke_other_sessions, name="revoke_other_sessions"),
    path("avatar/<int:pk>/", views.avatar, name="avatar"),
    path("parol-esdan-chiqdi/", views.password_help, name="password_help"),
    path(
        "parol-tiklash/",
        auth_views.PasswordResetView.as_view(
            template_name="accounts/password_reset_form.html",
            email_template_name="accounts/password_reset_email.txt",
            html_email_template_name="accounts/password_reset_email.html",
            subject_template_name="accounts/password_reset_subject.txt",
            form_class=SchoolPasswordResetForm,
            success_url=reverse_lazy("accounts:password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "parol-tiklash/yuborildi/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="accounts/password_reset_done.html"
        ),
        name="password_reset_done",
    ),
    path(
        "parol-tiklash/tayyor/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="accounts/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),
    path(
        "parol-tiklash/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="accounts/password_reset_confirm.html",
            form_class=SchoolSetPasswordForm,
            success_url=reverse_lazy("accounts:password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path("parol/", views.SchoolPasswordChangeView.as_view(), name="password_change"),
    path(
        "parol/tayyor/",
        auth_views.PasswordChangeDoneView.as_view(template_name="accounts/password_change_done.html"),
        name="password_change_done",
    ),
]

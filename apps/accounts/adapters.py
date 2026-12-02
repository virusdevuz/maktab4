"""Social account adapter for the school's Google OAuth flow.

The adapter deliberately does not auto-connect a Google identity to an
existing local account.  A person who registered with email/password must
sign in first and connect Google from the profile page.
"""
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.shortcuts import redirect
from django.urls import reverse

from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter

from apps.core.templatetags.ui import translate_label

from .models import UserProfile


User = get_user_model()


class SchoolSocialAccountAdapter(DefaultSocialAccountAdapter):
    def populate_user(self, request, sociallogin, data):
        user = super().populate_user(request, sociallogin, data)
        # Let allauth generate a collision-free nickname in save_user().
        user.username = ""
        return user

    def pre_social_login(self, request, sociallogin):
        """Stop an email collision before allauth can create a duplicate."""
        if sociallogin.is_existing:
            return

        email = (sociallogin.user.email or "").strip()
        if not email:
            return

        current_user = getattr(request, "user", None)
        existing = User.objects.filter(email__iexact=email)
        if current_user is not None and current_user.is_authenticated:
            if existing.exclude(pk=current_user.pk).exists():
                messages.error(
                    request,
                    translate_label(
                        "Bu email boshqa akkauntga tegishli. Google akkauntni "
                        "ulash uchun boshqa Google akkauntdan foydalaning."
                    ),
                )
                raise ImmediateHttpResponse(redirect("accounts:profile"))
            return

        if existing.exists():
            messages.error(
                request,
                translate_label(
                    "Bu email bilan akkaunt mavjud. Avval parol bilan kiring, "
                    "so‘ng profilingizdan Google akkauntni ulang."
                ),
            )
            raise ImmediateHttpResponse(redirect("accounts:login"))

    def is_auto_signup_allowed(self, request, sociallogin):
        email = (sociallogin.user.email or "").strip()
        if email and User.objects.filter(email__iexact=email).exists():
            return False
        return super().is_auto_signup_allowed(request, sociallogin)

    def save_user(self, request, sociallogin, form=None):
        user = super().save_user(request, sociallogin, form)
        # Google accounts are ordinary users.  Staff/superuser rights are only
        # granted deliberately from the dashboard.
        user.is_staff = False
        user.is_superuser = False
        user.email = (user.email or "").strip().lower()
        user.first_name = (user.first_name or "").strip()[:150]
        user.last_name = (user.last_name or "").strip()[:150]
        user.save(
            update_fields=[
                "is_staff",
                "is_superuser",
                "email",
                "first_name",
                "last_name",
            ]
        )
        UserProfile.objects.get_or_create(user=user)
        return user

    def get_connect_redirect_url(self, request, socialaccount):
        return reverse("accounts:profile")

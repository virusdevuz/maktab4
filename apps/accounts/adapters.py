"""Social account adapter for the school's Google OAuth flow.

Google accounts are connected automatically when Google supplies a verified
email address that matches an existing local account.  This keeps the normal
email/password login working while letting people use Google without a manual
"connect account" step.
"""
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.shortcuts import redirect
from django.urls import reverse

from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter

from apps.core.models import AuditLog
from apps.core.templatetags.ui import translate_label

from .models import UserProfile


User = get_user_model()


class SchoolSocialAccountAdapter(DefaultSocialAccountAdapter):
    def populate_user(self, request, sociallogin, data):
        user = super().populate_user(request, sociallogin, data)
        # Let allauth generate a collision-free nickname in save_user().
        user.username = ""
        return user

    @staticmethod
    def _email_is_verified(sociallogin, email):
        """Trust only an email that Google itself marked as verified."""
        addresses = [
            address
            for address in sociallogin.email_addresses
            if address.email and address.email.lower() == email.lower()
        ]
        if addresses:
            return any(address.verified for address in addresses)

        account = getattr(sociallogin, "account", None)
        extra_data = getattr(account, "extra_data", {}) or {}
        value = extra_data.get("email_verified", extra_data.get("verified_email"))
        return value is True or str(value).lower() in {"true", "1", "yes"}

    def pre_social_login(self, request, sociallogin):
        """Connect a verified Google email to an existing local account."""
        if sociallogin.is_existing or getattr(sociallogin, "account", None) is None:
            return

        email = (sociallogin.user.email or "").strip()
        if not email:
            return

        current_user = getattr(request, "user", None)
        matches = list(User.objects.filter(email__iexact=email)[:2])

        if current_user is not None and current_user.is_authenticated:
            # A signed-in person may connect their own Google account, but
            # must never attach a Google identity that belongs to someone else.
            if any(user.pk != current_user.pk for user in matches):
                messages.error(
                    request,
                    translate_label(
                        "Bu email boshqa akkauntga tegishli. Google akkauntni "
                        "ulash uchun boshqa Google akkauntdan foydalaning."
                    ),
                )
                raise ImmediateHttpResponse(redirect("accounts:profile"))
            return

        if not matches:
            return

        if len(matches) > 1:
            messages.error(
                request,
                translate_label(
                    "Bu email bilan bir nechta akkaunt mavjud. "
                    "Administratorga murojaat qiling."
                ),
            )
            raise ImmediateHttpResponse(redirect("accounts:login"))

        existing = matches[0]
        if not existing.is_active:
            messages.error(
                request,
                translate_label(
                    "Bu akkaunt faol emas. Administratorga murojaat qiling."
                ),
            )
            raise ImmediateHttpResponse(redirect("accounts:login"))

        if not self._email_is_verified(sociallogin, email):
            messages.error(
                request,
                translate_label(
                    "Google email manzili tasdiqlanmagan. "
                    "Google akkauntni ulab bo‘lmadi."
                ),
            )
            raise ImmediateHttpResponse(redirect("accounts:login"))

        sociallogin.user = existing
        sociallogin.account.user = existing
        try:
            sociallogin.account.save()
        except IntegrityError:
            messages.error(
                request,
                translate_label(
                    "Google akkauntni ulashda xatolik yuz berdi. "
                    "Qayta urinib ko‘ring."
                ),
            )
            raise ImmediateHttpResponse(redirect("accounts:login"))

        try:
            AuditLog.log(
                existing,
                "google_auto_connect",
                existing,
                f"Google akkaunti avtomatik ulandi: {email}",
            )
        except Exception:
            # An audit-log failure must never block an otherwise valid login.
            pass
        messages.success(
            request,
            translate_label(
                "Google akkaunt mavjud hisobingizga avtomatik ulandi."
            ),
        )

    def is_auto_signup_allowed(self, request, sociallogin):
        email = (sociallogin.user.email or "").strip()
        if email and User.objects.filter(email__iexact=email).exists():
            return False
        return super().is_auto_signup_allowed(request, sociallogin)

    def save_user(self, request, sociallogin, form=None):
        user = super().save_user(request, sociallogin, form)
        # New Google accounts are ordinary users.  Staff/superuser rights are
        # only granted deliberately from the dashboard.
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

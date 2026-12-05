"""Track authenticated browser sessions for the account security page."""
from __future__ import annotations

from django.utils import timezone

from apps.core.utils import ip_hash

from .models import UserSession


class SessionTrackingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not getattr(request.user, "is_authenticated", False):
            return response
        session_key = request.session.session_key
        if not session_key:
            return response
        UserSession.objects.update_or_create(
            session_key=session_key,
            defaults={
                "user": request.user,
                "user_agent": request.META.get("HTTP_USER_AGENT", "")[:300],
                "ip_hash": ip_hash(request),
                "last_seen": timezone.now(),
            },
        )
        return response

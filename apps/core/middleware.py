"""Security headers and simple middleware for the public site."""
from django.conf import settings
from django.utils import translation
from django.utils.deprecation import MiddlewareMixin


class QueryLanguageMiddleware:
    """Allow crawlers to request a language with ?lang=xx for hreflang URLs."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        lang = request.GET.get("lang", "")
        if lang in dict(settings.LANGUAGES):
            translation.activate(lang)
            request.LANGUAGE_CODE = lang
        response = self.get_response(request)
        if lang in dict(settings.LANGUAGES):
            response["Content-Language"] = lang
        return response


class SecurityHeadersMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        response.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.setdefault("X-Content-Type-Options", "nosniff")
        response.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        form_action = "'self'"
        if getattr(settings, "GOOGLE_CLIENT_ID", "") and getattr(settings, "GOOGLE_CLIENT_SECRET", ""):
            # The allauth POST redirects to Google's OAuth consent page.  Chrome
            # applies form-action to that redirect too, so the origin must be
            # explicitly allowed or the Google button silently does nothing.
            form_action += " https://accounts.google.com"
        csp = (
            "default-src 'self'; "
            "img-src 'self' data:; "
            "style-src 'self' 'unsafe-inline'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net; "
            "font-src 'self' data:; "
            "connect-src 'self'; "
            "worker-src 'self'; "
            "manifest-src 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            f"form-action {form_action}"
        )
        if settings.DEBUG:
            csp = csp.replace("script-src 'self' 'unsafe-inline'", "script-src 'self' 'unsafe-inline' 'unsafe-eval'")
        response.setdefault("Content-Security-Policy", csp)
        return response

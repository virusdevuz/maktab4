import mimetypes

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.contrib.sessions.models import Session
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import FormView

from apps.core.models import AuditLog, SiteSettings
from apps.core.utils import ip_hash

from .forms import ProfileForm, RegistrationForm, SchoolAuthenticationForm
from .models import UserProfile, UserSession


class SchoolLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = SchoolAuthenticationForm
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        # Django's LoginView injects `site` as a RequestSite object. The public
        # layout expects the editable SiteSettings instance instead.
        context = super().get_context_data(**kwargs)
        site = SiteSettings.load()
        context["site"] = site
        context["site_name"] = site.site_name
        return context

    def get_success_url(self):
        # Honour an explicit ?next=... first, but never send a regular user
        # into a staff-only area (which would bounce them back to login).
        redirect_to = self.get_redirect_url()
        if redirect_to:
            staff_only = redirect_to.startswith(("/dashboard/", "/admin/"))
            if self.request.user.is_staff or not staff_only:
                return redirect_to
        if self.request.user.is_staff:
            return reverse("dashboard:home")
        return reverse("core:home")

    def form_valid(self, form):
        response = super().form_valid(form)
        AuditLog.log(self.request.user, "login", self.request.user, "Saytga kirdi")
        return response


class RegisterView(FormView):
    template_name = "accounts/register.html"
    form_class = RegistrationForm
    success_url = reverse_lazy("core:home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("core:home")
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        site = SiteSettings.load()
        context["site"] = site
        context["site_name"] = site.site_name
        return context

    def form_valid(self, form):
        user = form.save()
        login(self.request, user, backend="django.contrib.auth.backends.ModelBackend")
        AuditLog.log(user, "register", user, "Yangi foydalanuvchi ro'yxatdan o'tdi")
        messages.success(self.request, "Ro'yxatdan o'tdingiz. Xush kelibsiz!")
        return super().form_valid(form)


class SchoolLogoutView(LogoutView):
    next_page = reverse_lazy("core:home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.session.session_key:
            UserSession.objects.filter(session_key=request.session.session_key).delete()
        return super().dispatch(request, *args, **kwargs)


class SchoolPasswordChangeView(PasswordChangeView):
    template_name = "accounts/password_change.html"
    form_class = PasswordChangeForm
    success_url = reverse_lazy("accounts:password_change_done")

    def form_valid(self, form):
        response = super().form_valid(form)
        AuditLog.log(self.request.user, "password_change", self.request.user, "Parol o'zgartirildi")
        return response


def password_help(request):
    context = {
        "meta_title": "Parolni tiklash",
        "meta_description": "Parolni unutgan foydalanuvchilar uchun administrator bilan bog‘lanish.",
        "canonical_path": request.path,
    }
    return render(request, "accounts/password_help.html", context)


@login_required
def profile(request):
    profile_obj, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = ProfileForm(
            request.POST,
            request.FILES,
            instance=profile_obj,
            user=request.user,
        )
        if form.is_valid():
            form.save()
            AuditLog.log(request.user, "profile_update", request.user, "Profil yangilandi")
            messages.success(request, "Profilingiz yangilandi.")
            return redirect("accounts:profile")
    else:
        form = ProfileForm(instance=profile_obj, user=request.user)
    current_key = request.session.session_key
    if current_key:
        UserSession.objects.update_or_create(
            session_key=current_key,
            defaults={
                "user": request.user,
                "user_agent": request.META.get("HTTP_USER_AGENT", "")[:300],
                "ip_hash": ip_hash(request),
            },
        )
    active_sessions = [
        {
            "session": session,
            "is_current": session.session_key == current_key,
        }
        for session in UserSession.objects.filter(user=request.user).order_by("-last_seen")[:20]
    ]
    context = {
        "form": form,
        "profile": profile_obj,
        "active_sessions": active_sessions,
        "meta_title": "Mening profilim",
        "meta_description": "Shaxsiy profil, avatar va aloqa ma’lumotlari.",
        "canonical_path": request.path,
    }
    return render(request, "accounts/profile.html", context)


@login_required
@require_POST
def revoke_other_sessions(request):
    current_key = request.session.session_key
    others = UserSession.objects.filter(user=request.user).exclude(
        session_key=current_key
    )
    keys = list(others.values_list("session_key", flat=True))
    if keys:
        Session.objects.filter(session_key__in=keys).delete()
    others.delete()
    AuditLog.log(
        request.user,
        "session_revoke",
        request.user,
        f"Boshqa qurilmalardan chiqildi: {len(keys)} ta sessiya",
    )
    messages.success(request, "Boshqa qurilmalardan chiqildi.")
    return redirect("accounts:profile")


@login_required
def avatar(request, pk):
    profile_obj = get_object_or_404(UserProfile, user_id=pk)
    if request.user.pk != profile_obj.user_id and not request.user.is_staff:
        raise Http404
    if not profile_obj.avatar:
        raise Http404
    try:
        file_handle = profile_obj.avatar.open("rb")
    except FileNotFoundError:
        raise Http404
    content_type, _ = mimetypes.guess_type(profile_obj.avatar.name)
    response = FileResponse(
        file_handle,
        content_type=content_type or "application/octet-stream",
    )
    response["Cache-Control"] = "private, max-age=300"
    return response

from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import urlencode

from apps.core.models import AuditLog
from apps.core.utils import ip_hash

from .forms import ContactForm
from .models import ContactMessage


def index(request):
    sent = False
    if request.method == "POST" and not request.user.is_authenticated:
        messages.warning(
            request,
            "Murojaat yuborish uchun tizimga kiring yoki ro‘yxatdan o‘ting.",
        )
        return redirect(f"{reverse('accounts:login')}?{urlencode({'next': request.path})}")

    if request.method == "POST":
        form = ContactForm(request.POST)
        hashed_ip = ip_hash(request)
        window_start = timezone.now() - timedelta(hours=1)
        recent = ContactMessage.objects.filter(
            created_at__gte=window_start, ip_hash=hashed_ip
        ).count()
        if hashed_ip and recent >= settings.CONTACT_RATE_LIMIT:
            form.add_error(
                None,
                "Bir soat ichida yuborilgan murojaatlar soni chegaradan oshdi. Keyinroq urinib ko‘ring.",
            )
        elif form.is_valid():
            if form.cleaned_data.get("website"):
                form.add_error(None, "Murojaat yuborilmadi.")
            else:
                message_obj = form.save(commit=False)
                message_obj.user = request.user
                message_obj.ip_hash = hashed_ip
                message_obj.user_agent = request.META.get("HTTP_USER_AGENT", "")[:300]
                message_obj.save()
                AuditLog.log(
                    request.user,
                    "contact_message",
                    message_obj,
                    "Yangi murojaat qabul qilindi",
                )
                if (
                    settings.EMAIL_BACKEND
                    != "django.core.mail.backends.console.EmailBackend"
                    or settings.DEBUG
                ):
                    try:
                        send_mail(
                            subject=f"Sayt murojaati: {message_obj.subject}",
                            message=(
                                f"{message_obj.name}\n{message_obj.email}\n"
                                f"{message_obj.phone}\n\n{message_obj.message}"
                            ),
                            from_email=settings.DEFAULT_FROM_EMAIL,
                            recipient_list=[settings.DEFAULT_FROM_EMAIL],
                            fail_silently=True,
                        )
                    except Exception:
                        pass
                messages.success(request, "Murojaatingiz qabul qilindi. Rahmat!")
                return redirect("contact:success")
    elif request.user.is_authenticated:
        form = ContactForm(
            initial={
                "name": request.user.get_full_name() or request.user.get_username(),
                "email": request.user.email,
            }
        )
    else:
        form = None

    context = {
        "form": form,
        "sent": sent,
        "meta_title": "Bog'lanish",
        "meta_description": "Maktab bilan bog'lanish, savollar va murojaatlar.",
        "canonical_path": request.path,
    }
    return render(request, "contact/index.html", context)


def success(request):
    context = {
        "meta_title": "Murojaat qabul qilindi",
        "meta_description": "Murojaatingiz maktab boshqaruviga yuborildi.",
        "canonical_path": request.path,
    }
    return render(request, "contact/success.html", context)

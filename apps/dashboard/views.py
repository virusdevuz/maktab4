"""Custom editorial dashboard. Staff-only and permission-checked."""
from __future__ import annotations

import csv
import mimetypes
import secrets
from datetime import timedelta
from functools import wraps
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ValidationError
from django.db.models import Count, Q, Sum
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.achievements.models import Achievement
from apps.analytics.models import PageViewCounter, PageViewReferrer, SearchQueryLog
from apps.announcements.models import Announcement, AnnouncementCategory
from apps.announcements.services import archive_expired_announcements
from apps.contact.models import ContactMessage
from apps.core.models import (
    ApprovalStatus,
    AuditLog,
    MediaAsset,
    PublicationStatus,
    SourceDocument,
    VerificationStatus,
)
from apps.documents.models import PublicDocument
from apps.events.models import Event
from apps.gallery.models import GalleryAlbum
from apps.library.models import ArchiveDocument
from apps.gallery.models import GalleryAlbum
from apps.graduates.models import GraduateProfile
from apps.history.models import HistoricalEvent, HistoricalPeriod
from apps.leadership.models import LeadershipProfile
from apps.library.models import ArchiveDocument
from apps.news.models import NewsArticle
from apps.partnerships.models import InternationalProject, Partnership
from apps.school.models import EducationalDirection, SchoolFact
from apps.source_import.models import DataConflict, ImageReview, ImportBatch
from apps.teachers.models import TeacherProfile

from .categories import CATEGORY_TYPES, category_form_class
from .forms import (
    AchievementForm,
    AnnouncementCategoryForm,
    AnnouncementForm,
    EventForm,
    GalleryAlbumForm,
    GalleryImageForm,
    LeadershipForm,
    LibraryForm,
    NewsForm,
    TeacherForm,
    UserRoleForm,
)


def staff_required(view):
    """Allow only active staff members into the editorial dashboard."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), reverse("accounts:login"))
        if not (request.user.is_active and request.user.is_staff):
            messages.error(request, "Bu sahifa faqat administratorlar uchun.")
            return redirect("core:home")
        return view(request, *args, **kwargs)

    return wrapper


User = get_user_model()

CONTENT_MODELS = {
    "facts": ("Faktlar", SchoolFact),
    "directions": ("Ta'lim yo'nalishlari", EducationalDirection),
    "periods": ("Tarixiy davrlar", HistoricalPeriod),
    "history-events": ("Tarixiy voqealar", HistoricalEvent),
    "leaders": ("Rahbarlar", LeadershipProfile),
    "teachers": ("Ustozlar", TeacherProfile),
    "graduates": ("Bitiruvchilar", GraduateProfile),
    "achievements": ("Yutuqlar", Achievement),
    "partnerships": ("Hamkorlar", Partnership),
    "projects": ("Xalqaro loyihalar", InternationalProject),
    "news": ("Yangiliklar", NewsArticle),
    "announcements": ("E'lonlar", Announcement),
    "events": ("Tadbirlar", Event),
    "gallery": ("Galereya albomlari", GalleryAlbum),
    "library": ("Kutubxona", ArchiveDocument),
    "documents": ("Hujjatlar", PublicDocument),
}

# Models with a first-class create/edit form in the custom dashboard.
CONTENT_FORMS = {
    "leaders": LeadershipForm,
    "teachers": TeacherForm,
    "achievements": AchievementForm,
    "news": NewsForm,
    "announcements": AnnouncementForm,
    "events": EventForm,
    "gallery": GalleryAlbumForm,
    "library": LibraryForm,
}

LABELS = {
    "status": dict(PublicationStatus.choices),
    "verification_status": dict(VerificationStatus.choices),
    "approval_status": dict(ApprovalStatus.choices),
}

STATUS_COLORS = {
    "imported": "slate",
    "draft": "slate",
    "needs_verification": "amber",
    "verified": "blue",
    "approved": "teal",
    "published": "green",
    "archived": "slate",
}


def _record_title(obj):
    for field in ("title", "full_name", "name", "label", "site_title"):
        value = getattr(obj, field, "")
        if value:
            return str(value)[:110]
    return str(obj)[:110]


def _admin_url(obj):
    meta = obj._meta
    return reverse(f"admin:{meta.app_label}_{meta.model_name}_change", args=[obj.pk])


def _workflow_models():
    return CONTENT_MODELS


@staff_required
def home(request):
    archive_expired_announcements()
    today = timezone.localdate()
    now = timezone.now()
    expiring_announcements = Announcement.objects.filter(
        status=PublicationStatus.PUBLISHED,
        expires_at__gte=now,
        expires_at__lte=now + timedelta(days=7),
    ).order_by("expires_at")[:5]
    recently_expired_announcements = Announcement.objects.filter(
        status=PublicationStatus.ARCHIVED,
        expires_at__gte=now - timedelta(days=7),
        expires_at__lte=now,
    ).order_by("-expires_at")[:5]
    week_ago = timezone.now() - timedelta(days=7)
    counts = {}
    for key, (label, model) in CONTENT_MODELS.items():
        counts[key] = {
            "label": label,
            "total": model.objects.count(),
            "public": model.objects.public().count() if hasattr(model.objects, "public") else 0,
            "pending": model.objects.exclude(status="published").count(),
        }
    total_records = sum(item["total"] for item in counts.values())
    public_records = sum(item["public"] for item in counts.values())
    view_total = PageViewCounter.objects.aggregate(total=Sum("count"))["total"] or 0
    view_week = (
        PageViewCounter.objects.filter(day__gte=today - timedelta(days=7)).aggregate(total=Sum("count"))["total"] or 0
    )
    context = {
        "counts": counts,
        "total_records": total_records,
        "public_records": public_records,
        "view_total": view_total,
        "view_week": view_week,
        "new_messages": ContactMessage.objects.filter(status="new").count(),
        "open_conflicts": DataConflict.objects.filter(status__in=["open", "review"]).count(),
        "pending_images": ImageReview.objects.filter(status="pending").count(),
        "recent_audit": AuditLog.objects.select_related("user")[:8],
        "recent_batches": ImportBatch.objects.all()[:3],
        "recent_messages": ContactMessage.objects.all()[:5],
        "expiring_announcements": expiring_announcements,
        "recently_expired_announcements": recently_expired_announcements,
        "meta_title": "Boshqaruv paneli",
        "is_dashboard": True,
    }
    return render(request, "dashboard/home.html", context)


@staff_required
def content(request):
    archive_expired_announcements()
    model_key = request.GET.get("model", "history-events")
    if model_key not in CONTENT_MODELS:
        model_key = "history-events"
    label, model = CONTENT_MODELS[model_key]
    qs = model.objects.all()
    status = request.GET.get("status", "").strip()
    verification = request.GET.get("tekshiruv", "").strip()
    q = request.GET.get("q", "").strip()
    if status in PublicationStatus.values:
        qs = qs.filter(status=status)
    if verification in VerificationStatus.values:
        qs = qs.filter(verification_status=verification)
    if q:
        qs = qs.filter(
            Q(title__icontains=q)
            | Q(full_name__icontains=q)
            | Q(name__icontains=q)
            | Q(label__icontains=q)
        )
    can_crud = model_key in CONTENT_FORMS
    rows = []
    for obj in qs[:80]:
        edit_url = (
            reverse("dashboard:content_edit", args=[model_key, obj.pk])
            if can_crud
            else _admin_url(obj)
        )
        rows.append(
            {
                "obj": obj,
                "title": _record_title(obj),
                "admin_url": _admin_url(obj),
                "edit_url": edit_url,
                "delete_url": (
                    reverse("dashboard:content_delete", args=[model_key, obj.pk])
                    if can_crud
                    else ""
                ),
                "status": getattr(obj, "status", ""),
                "verification": getattr(obj, "verification_status", ""),
                "approval": getattr(obj, "approval_status", ""),
                "status_display": LABELS["status"].get(getattr(obj, "status", ""), ""),
                "verification_display": LABELS["verification_status"].get(getattr(obj, "verification_status", ""), ""),
                "approval_display": LABELS["approval_status"].get(getattr(obj, "approval_status", ""), ""),
                "published_at": getattr(obj, "published_at", None),
                "can_workflow": request.user.has_perm(
                    f"{model._meta.app_label}.change_{model._meta.model_name}"
                ),
            }
        )
    context = {
        "model_key": model_key,
        "label": label,
        "models": [
            {"key": key, "label": item[0], "total": item[1].objects.count()}
            for key, item in CONTENT_MODELS.items()
        ],
        "rows": rows,
        "total": qs.count(),
        "statuses": PublicationStatus.choices,
        "verifications": VerificationStatus.choices,
        "q": q,
        "active_status": status,
        "active_verification": verification,
        "can_crud": can_crud,
        "create_url": (
            reverse("dashboard:content_create", args=[model_key]) if can_crud else ""
        ),
        "crud_models": [
            {"key": key, "label": CONTENT_MODELS[key][0]}
            for key in CONTENT_FORMS
        ],
        "meta_title": "Kontent boshqaruvi",
        "is_dashboard": True,
    }
    return render(request, "dashboard/content.html", context)


@staff_required
def review_queue(request):
    rows = []
    for key, (label, model) in CONTENT_MODELS.items():
        if not hasattr(model.objects, "public"):
            continue
        qs = model.objects.filter(
            Q(verification_status__in=[VerificationStatus.UNVERIFIED, VerificationStatus.PENDING])
            | Q(approval_status=ApprovalStatus.PENDING)
            | Q(status__in=[PublicationStatus.IMPORTED, PublicationStatus.REQUIRES_VERIFICATION])
        ).exclude(status=PublicationStatus.ARCHIVED)
        for obj in qs[:30]:
            rows.append(
                {
                    "key": key,
                    "label": label,
                    "title": _record_title(obj),
                    "obj": obj,
                    "admin_url": _admin_url(obj),
                    "verification_display": LABELS["verification_status"].get(obj.verification_status, ""),
                    "approval_display": LABELS["approval_status"].get(obj.approval_status, ""),
                    "status_display": LABELS["status"].get(obj.status, ""),
                }
            )
    context = {
        "rows": rows,
        "total": len(rows),
        "open_conflicts": DataConflict.objects.filter(
            status__in=[DataConflict.Status.OPEN, DataConflict.Status.REVIEW]
        ).count(),
        "pending_images": ImageReview.objects.filter(
            status=ImageReview.Status.PENDING
        ).count(),
        "meta_title": "Tekshiruv navbati",
        "is_dashboard": True,
    }
    return render(request, "dashboard/review.html", context)


@staff_required
def media_review(request):
    images = ImageReview.objects.select_related("media_asset").all()[:100]
    assets = MediaAsset.objects.all()[:60]
    context = {
        "images": images,
        "assets": assets,
        "pending_images": ImageReview.objects.filter(status="pending").count(),
        "missing_context": ImageReview.objects.filter(status="needs_context").count(),
        "approved_images": ImageReview.objects.filter(status="approved").count(),
        "rejected_images": ImageReview.objects.filter(status="rejected").count(),
        "meta_title": "Suratlar tekshiruvi",
        "is_dashboard": True,
    }
    return render(request, "dashboard/media.html", context)


@staff_required
def sources(request):
    docs = SourceDocument.objects.annotate(reference_count=Count("references"))
    batches = ImportBatch.objects.all()[:12]
    conflicts = DataConflict.objects.all()[:30]
    context = {
        "documents": docs,
        "batches": batches,
        "conflicts": conflicts,
        "open_conflicts": DataConflict.objects.filter(status__in=["open", "review"]).count(),
        "meta_title": "Manbalar auditi",
        "is_dashboard": True,
    }
    return render(request, "dashboard/sources.html", context)


@staff_required
def analytics(request):
    today = timezone.localdate()
    start = today - timedelta(days=29)
    daily = (
        PageViewCounter.objects.filter(day__gte=start)
        .values("day")
        .annotate(total=Sum("count"))
        .order_by("day")
    )
    top_pages = (
        PageViewCounter.objects.filter(day__gte=start)
        .values("path")
        .annotate(total=Sum("count"))
        .order_by("-total")[:20]
    )
    total = PageViewCounter.objects.aggregate(total=Sum("count"))["total"] or 0
    period_total = sum(row["total"] for row in daily)
    week_start = today - timedelta(days=6)
    previous_week_start = week_start - timedelta(days=7)
    week_total = (
        PageViewCounter.objects.filter(day__gte=week_start)
        .aggregate(total=Sum("count"))["total"]
        or 0
    )
    previous_week_total = (
        PageViewCounter.objects.filter(
            day__gte=previous_week_start, day__lt=week_start
        ).aggregate(total=Sum("count"))["total"]
        or 0
    )
    week_growth = (
        round(((week_total - previous_week_total) / previous_week_total) * 100)
        if previous_week_total
        else (100 if week_total else 0)
    )
    top_referrers = (
        PageViewReferrer.objects.filter(day__gte=start)
        .values("host")
        .annotate(total=Sum("count"))
        .order_by("-total")[:10]
    )
    top_searches = (
        SearchQueryLog.objects.filter(created_at__date__gte=start)
        .values("query")
        .annotate(total=Count("id"))
        .order_by("-total", "query")[:10]
    )
    context = {
        "daily": list(daily),
        "top_pages": top_pages,
        "top_referrers": top_referrers,
        "top_searches": top_searches,
        "total": total,
        "period_total": period_total,
        "week_total": week_total,
        "previous_week_total": previous_week_total,
        "week_growth": week_growth,
        "meta_title": "Statistika",
        "is_dashboard": True,
    }
    return render(request, "dashboard/analytics.html", context)


@staff_required
def analytics_export(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="4-maktab-statistika.csv"'
    writer = csv.writer(response)
    writer.writerow(["sana", "sahifa", "ko'rishlar"])
    for row in PageViewCounter.objects.order_by("-day", "path")[:5000]:
        writer.writerow([row.day.isoformat(), row.path, row.count])
    return response


@staff_required
def messages_list(request):
    qs = ContactMessage.objects.all()
    status = request.GET.get("status", "").strip()
    if status in ContactMessage.Status.values:
        qs = qs.filter(status=status)
    context = {
        "messages_list": qs,
        "statuses": ContactMessage.Status.choices,
        "active_status": status,
        "total": qs.count(),
        "meta_title": "Murojaat formasi",
        "is_dashboard": True,
    }
    return render(request, "dashboard/messages.html", context)


@staff_required
def audit_log(request):
    logs = AuditLog.objects.select_related("user")[:300]
    context = {
        "logs": logs,
        "meta_title": "Audit jurnali",
        "is_dashboard": True,
    }
    return render(request, "dashboard/audit.html", context)


@staff_required
def profile(request):
    profile_obj = getattr(request.user, "profile", None)
    if profile_obj is None:
        from apps.accounts.models import UserProfile

        profile_obj = UserProfile.objects.create(user=request.user)
    context = {
        "profile": profile_obj,
        "meta_title": "Profil",
        "is_dashboard": True,
    }
    return render(request, "dashboard/profile.html", context)


@staff_required
@require_POST
def workflow_action(request, model_key, pk, action):
    if model_key not in CONTENT_MODELS:
        raise Http404
    label, model = CONTENT_MODELS[model_key]
    obj = get_object_or_404(model, pk=pk)
    if not request.user.has_perm(f"{model._meta.app_label}.change_{model._meta.model_name}"):
        messages.error(request, "Bu amal uchun ruxsatingiz yo'q.")
        return redirect(request.POST.get("next") or reverse("dashboard:review"))
    try:
        if action == "verify":
            obj.mark_verified(request.user, "Dashboard orqali tekshirildi.")
            messages.success(request, f"「{_record_title(obj)}」 tekshirildi.")
        elif action == "approve":
            obj.mark_approved(request.user, "Dashboard orqali nashrga ruxsat berildi.")
            messages.success(request, "Nashr ruxsati berildi.")
        elif action == "publish":
            obj.publish(request.user)
            messages.success(request, "Yozuv e'lon qilindi.")
        elif action == "archive":
            obj.archive(request.user)
            messages.success(request, "Yozuv arxivlandi.")
        elif action == "submit":
            obj.status = PublicationStatus.REQUIRES_VERIFICATION
            obj.save(update_fields=["status"])
            AuditLog.log(request.user, "submit_review", obj, "Tekshiruvga yuborildi")
            messages.success(request, "Tekshiruvga yuborildi.")
        else:
            messages.error(request, "Noma'lum amal.")
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    return redirect(request.POST.get("next") or reverse("dashboard:content") + f"?model={model_key}")


@staff_required
@require_POST
def media_action(request, pk, action):
    asset = get_object_or_404(MediaAsset, pk=pk)
    if not request.user.has_perm("core.change_mediaasset"):
        messages.error(request, "Ruxsat yo'q.")
        return redirect("dashboard:media")
    if action == "approve":
        asset.review_status = MediaAsset.ReviewStatus.APPROVED
        asset.publication_approval = ApprovalStatus.APPROVED
        asset.is_public = True
        asset.save(update_fields=["review_status", "publication_approval", "is_public"])
        AuditLog.log(request.user, "approve_media", asset, "Surat nashrga ruxsat berildi")
        messages.success(request, "Surat tasdiqlandi.")
    elif action == "reject":
        asset.review_status = MediaAsset.ReviewStatus.REJECTED
        asset.is_public = False
        asset.save(update_fields=["review_status", "is_public"])
        AuditLog.log(request.user, "reject_media", asset, "Surat rad etildi")
        messages.success(request, "Surat rad etildi.")
    return redirect("dashboard:media")


@staff_required
@require_POST
def image_review_action(request, pk, action):
    item = get_object_or_404(ImageReview, pk=pk)
    if action == "approve":
        item.status = ImageReview.Status.APPROVED
        item.publication_approved = True
        messages.success(request, "Nomzod tasdiqlandi. Endi media aktiv yaratish mumkin.")
    elif action == "reject":
        item.status = ImageReview.Status.REJECTED
        item.publication_approved = False
        messages.success(request, "Nomzod rad etildi.")
    elif action == "needs_context":
        item.status = ImageReview.Status.NEEDS_CONTEXT
        messages.success(request, "Qo'shimcha izoh talab qilindi.")
    item.save()
    AuditLog.log(request.user, f"image_{action}", item, f"Surat nomzodi: {item.sha256[:10]}")
    return redirect("dashboard:media")


@staff_required
def private_image(request, pk):
    item = get_object_or_404(ImageReview, pk=pk)
    candidate = (settings.PRIVATE_SOURCES_ROOT / item.candidate_file).resolve()
    root = settings.PRIVATE_SOURCES_ROOT.resolve()
    if root not in candidate.parents or not candidate.exists():
        raise Http404
    content_type, _ = mimetypes.guess_type(candidate.name)
    if not content_type or not content_type.startswith("image/"):
        content_type = "application/octet-stream"
    return FileResponse(open(candidate, "rb"), content_type=content_type)


@staff_required
@require_POST
def message_status(request, pk):
    obj = get_object_or_404(ContactMessage, pk=pk)
    status = request.POST.get("status")
    if status in ContactMessage.Status.values:
        obj.status = status
        obj.save(update_fields=["status"])
        AuditLog.log(request.user, "message_status", obj, f"Murojaat holati: {status}")
    return redirect("dashboard:messages")

@staff_required
def content_create(request, model_key):
    if model_key not in CONTENT_FORMS:
        raise Http404
    label, model = CONTENT_MODELS[model_key]
    form_class = CONTENT_FORMS[model_key]
    if request.method == "POST":
        form = form_class(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            obj = form.save()
            AuditLog.log(request.user, "create", obj, f"{label}: {_record_title(obj)} yaratildi")
            messages.success(
                request, f"{label} yozuvi saqlandi va saytda e'lon qilindi."
            )
            return redirect(f"{reverse('dashboard:content')}?model={model_key}")
    else:
        form = form_class(user=request.user)
    context = {
        "form": form,
        "model_key": model_key,
        "label": label,
        "is_create": True,
        "meta_title": f"{label} qo'shish",
        "is_dashboard": True,
    }
    return render(request, "dashboard/content_form.html", context)


@staff_required
def content_edit(request, model_key, pk):
    if model_key not in CONTENT_FORMS:
        raise Http404
    label, model = CONTENT_MODELS[model_key]
    obj = get_object_or_404(model, pk=pk)
    form_class = CONTENT_FORMS[model_key]
    if request.method == "POST":
        form = form_class(request.POST, request.FILES, instance=obj, user=request.user)
        if form.is_valid():
            obj = form.save()
            AuditLog.log(request.user, "edit", obj, f"{label}: {_record_title(obj)} tahrirlandi")
            messages.success(request, f"{label} yozuvi tahrirlandi va saytda yangilandi.")
            return redirect(f"{reverse('dashboard:content')}?model={model_key}")
    else:
        form = form_class(instance=obj, user=request.user)
    current_image = getattr(obj, "image", None) or getattr(obj, "cover", None)
    context = {
        "form": form,
        "object": obj,
        "current_image": current_image,
        "model_key": model_key,
        "label": label,
        "is_create": False,
        "gallery_images": (
            obj.images.select_related("asset").all() if model_key == "gallery" else None
        ),
        "gallery_form": (
            GalleryImageForm(album=obj) if model_key == "gallery" else None
        ),
        "meta_title": f"{label} tahriri",
        "is_dashboard": True,
    }
    return render(request, "dashboard/content_form.html", context)


@staff_required
@require_POST
def content_delete(request, model_key, pk):
    if model_key not in CONTENT_FORMS:
        raise Http404
    label, model = CONTENT_MODELS[model_key]
    obj = get_object_or_404(model, pk=pk)
    title = _record_title(obj)
    AuditLog.log(request.user, "delete", obj, f"{label}: {title} o'chirildi")
    obj.delete()
    messages.success(request, f"{label} yozuvi o'chirildi.")
    return redirect(f"{reverse('dashboard:content')}?model={model_key}")


@staff_required
def categories_hub(request):
    categories = []
    for kind, config in CATEGORY_TYPES.items():
        model = config["model"]
        categories.append(
            {
                "kind": kind,
                "label": config["label"],
                "short_label": config["short_label"],
                "icon": config["icon"],
                "total": model.objects.count(),
                "used": model.objects.aggregate(
                    total=Count(config["related_name"])
                )["total"]
                or 0,
            }
        )
    fixed_categories = [
        {
            "label": "Galereya toifalari",
            "choices": GalleryAlbum.Category.choices,
        },
        {
            "label": "Kutubxona toifalari",
            "choices": ArchiveDocument.Category.choices,
        },
        {
            "label": "Hujjat toifalari",
            "choices": PublicDocument.Category.choices,
        },
    ]
    return render(
        request,
        "dashboard/categories.html",
        {
            "categories": categories,
            "fixed_categories": fixed_categories,
            "meta_title": "Toifalar",
            "is_dashboard": True,
        },
    )


def _category_config(kind):
    config = CATEGORY_TYPES.get(kind)
    if config is None:
        raise Http404
    return config


@staff_required
def category_list(request, kind):
    config = _category_config(kind)
    rows = list(
        config["model"].objects.annotate(
            related_count=Count(config["related_name"])
        )
    )
    return render(
        request,
        "dashboard/category_list.html",
        {
            "kind": kind,
            "label": config["label"],
            "short_label": config["short_label"],
            "icon": config["icon"],
            "fields": config["fields"],
            "rows": rows,
            "total": len(rows),
            "meta_title": config["label"],
            "is_dashboard": True,
        },
    )


@staff_required
def category_create(request, kind):
    config = _category_config(kind)
    form_class = category_form_class(kind)
    if request.method == "POST":
        form = form_class(request.POST)
        if form.is_valid():
            obj = form.save()
            AuditLog.log(
                request.user,
                "category_create",
                obj,
                f"{config['label']}: {obj.name} yaratildi",
            )
            messages.success(request, f"{config['label']} yozuvi qo'shildi.")
            return redirect("dashboard:category_list", kind=kind)
    else:
        form = form_class()
    for field in form.fields.values():
        field.widget.attrs.setdefault("class", "field")
    return render(
        request,
        "dashboard/category_form.html",
        {
            "kind": kind,
            "label": config["label"],
            "form": form,
            "is_create": True,
            "meta_title": f"{config['label']} qo'shish",
            "is_dashboard": True,
        },
    )


@staff_required
def category_edit(request, kind, pk):
    config = _category_config(kind)
    obj = get_object_or_404(config["model"], pk=pk)
    form_class = category_form_class(kind)
    if request.method == "POST":
        form = form_class(request.POST, instance=obj)
        if form.is_valid():
            obj = form.save()
            AuditLog.log(
                request.user,
                "category_edit",
                obj,
                f"{config['label']}: {obj.name} tahrirlandi",
            )
            messages.success(request, f"{config['label']} yozuvi yangilandi.")
            return redirect("dashboard:category_list", kind=kind)
    else:
        form = form_class(instance=obj)
    for field in form.fields.values():
        field.widget.attrs.setdefault("class", "field")
    return render(
        request,
        "dashboard/category_form.html",
        {
            "kind": kind,
            "label": config["label"],
            "form": form,
            "object": obj,
            "is_create": False,
            "meta_title": f"{config['label']} tahriri",
            "is_dashboard": True,
        },
    )


@staff_required
@require_POST
def category_delete(request, kind, pk):
    config = _category_config(kind)
    obj = get_object_or_404(config["model"], pk=pk)
    name = obj.name
    obj.delete()
    AuditLog.log(
        request.user,
        "category_delete",
        None,
        f"{config['label']}: {name} o'chirildi",
    )
    messages.success(request, f"{config['label']} yozuvi o'chirildi.")
    return redirect("dashboard:category_list", kind=kind)


@staff_required
def announcement_categories(request):
    categories = AnnouncementCategory.objects.annotate(
        announcement_count=Count("announcements")
    ).order_by("order", "name")
    context = {
        "categories": categories,
        "meta_title": "E'lon toifalari",
        "is_dashboard": True,
    }
    return render(request, "dashboard/announcement_categories.html", context)


@staff_required
def announcement_category_create(request):
    if request.method == "POST":
        form = AnnouncementCategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            AuditLog.log(
                request.user,
                "announcement_category_create",
                category,
                f"E'lon toifasi yaratildi: {category.name}",
            )
            messages.success(request, "E'lon toifasi qo'shildi.")
            return redirect("dashboard:announcement_categories")
    else:
        form = AnnouncementCategoryForm()
    return render(
        request,
        "dashboard/announcement_category_form.html",
        {
            "form": form,
            "is_create": True,
            "meta_title": "E'lon toifasi qo'shish",
            "is_dashboard": True,
        },
    )


@staff_required
def announcement_category_edit(request, pk):
    category = get_object_or_404(AnnouncementCategory, pk=pk)
    if request.method == "POST":
        form = AnnouncementCategoryForm(request.POST, instance=category)
        if form.is_valid():
            category = form.save()
            AuditLog.log(
                request.user,
                "announcement_category_edit",
                category,
                f"E'lon toifasi tahrirlandi: {category.name}",
            )
            messages.success(request, "E'lon toifasi yangilandi.")
            return redirect("dashboard:announcement_categories")
    else:
        form = AnnouncementCategoryForm(instance=category)
    return render(
        request,
        "dashboard/announcement_category_form.html",
        {
            "form": form,
            "object": category,
            "is_create": False,
            "meta_title": "E'lon toifasi tahriri",
            "is_dashboard": True,
        },
    )


@staff_required
@require_POST
def announcement_category_delete(request, pk):
    category = get_object_or_404(AnnouncementCategory, pk=pk)
    name = category.name
    category.delete()
    AuditLog.log(
        request.user,
        "announcement_category_delete",
        None,
        f"E'lon toifasi o'chirildi: {name}",
    )
    messages.success(request, "E'lon toifasi o'chirildi.")
    return redirect("dashboard:announcement_categories")


@staff_required
@require_POST
def gallery_image_add(request, pk):
    album = get_object_or_404(GalleryAlbum, pk=pk)
    form = GalleryImageForm(request.POST, request.FILES, album=album)
    if form.is_valid():
        image = form.save()
        AuditLog.log(request.user, "gallery_image_add", album, f"Albomga surat qo'shildi: {image.pk}")
        messages.success(request, "Surat albomga qo'shildi.")
    else:
        messages.error(request, "Suratni yuklashda xatolik yuz berdi. Faylni tekshirib qayta urinib ko'ring.")
    return redirect("dashboard:content_edit", model_key="gallery", pk=album.pk)


@staff_required
@require_POST
def gallery_image_delete(request, pk):
    image = get_object_or_404(GalleryImage, pk=pk)
    album_pk = image.album_id
    AuditLog.log(request.user, "gallery_image_delete", image.album, f"Galereya surati o'chirildi: {image.pk}")
    image.delete()
    messages.success(request, "Surat albomdan o'chirildi.")
    return redirect("dashboard:content_edit", model_key="gallery", pk=album_pk)


@staff_required
def users_list(request):
    q = request.GET.get("q", "").strip()
    role = request.GET.get("role", "").strip()
    qs = User.objects.all().order_by("-date_joined", "-id")
    if q:
        qs = qs.filter(
            Q(username__icontains=q)
            | Q(email__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
        )
    if role == "admin":
        qs = qs.filter(is_staff=True)
    elif role == "user":
        qs = qs.filter(is_staff=False)
    rows = [
        {"obj": user_obj, "form": UserRoleForm(user=user_obj)}
        for user_obj in qs[:300]
    ]
    context = {
        "rows": rows,
        "total": qs.count(),
        "admin_count": User.objects.filter(is_staff=True).count(),
        "member_count": User.objects.filter(is_staff=False).count(),
        "q": q,
        "active_role": role,
        "meta_title": "Foydalanuvchilar",
        "is_dashboard": True,
    }
    return render(request, "dashboard/users.html", context)


@staff_required
@require_POST
def user_password_reset(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    if user_obj == request.user:
        messages.info(
            request,
            "O‘z parolingizni «Parolni o‘zgartirish» sahifasida yangilang.",
        )
        return redirect("accounts:password_change")
    if user_obj.is_superuser and not request.user.is_superuser:
        messages.error(
            request,
            "Superuser parolini faqat superuser yangilay oladi.",
        )
        return redirect("dashboard:users")

    temporary_password = secrets.token_urlsafe(12)
    user_obj.set_password(temporary_password)
    user_obj.save(update_fields=["password"])
    profile = getattr(user_obj, "profile", None)
    if profile is not None:
        profile.must_change_password = True
        profile.save(update_fields=["must_change_password"])
    AuditLog.log(
        request.user,
        "user_password_reset",
        user_obj,
        f"{user_obj.get_full_name() or user_obj.get_username()} uchun vaqtinchalik parol yaratildi",
    )
    messages.success(
        request,
        (
            f"{user_obj.get_full_name() or user_obj.get_username()} uchun yangi "
            f"vaqtinchalik parol: {temporary_password}. Foydalanuvchiga yuboring; "
            "u tizimga kirgach parolni o‘zgartirsin."
        ),
    )
    return redirect("dashboard:users")


@staff_required
@require_POST
def user_role(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    if user_obj == request.user:
        messages.error(request, "O‘z huquqingizni o‘zgartira olmaysiz.")
        return redirect("dashboard:users")
    if user_obj.is_superuser:
        messages.error(request, "Superuser huquqini bu sahifada o‘zgartirib bo‘lmaydi.")
        return redirect("dashboard:users")
    form = UserRoleForm(request.POST, user=user_obj)
    if form.is_valid():
        role = form.cleaned_data["role"]
        user_obj.is_staff = role == "admin"
        user_obj.save(update_fields=["is_staff"])
        AuditLog.log(request.user, "user_role", user_obj, f"{user_obj} huquqi: {role}")
        messages.success(
            request,
            f"{user_obj.get_full_name() or user_obj.get_username()} huquqi yangilandi.",
        )
    else:
        messages.error(request, "Huquqni saqlashda xatolik yuz berdi.")
    return redirect("dashboard:users")

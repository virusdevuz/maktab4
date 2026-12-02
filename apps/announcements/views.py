from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import Announcement, AnnouncementCategory


def _base_queryset():
    return Announcement.objects.public().select_related("category", "cover")


def index(request):
    announcements = _base_queryset()
    q = request.GET.get("q", "").strip()
    category_slug = request.GET.get("kategoriya", "").strip()
    if q:
        announcements = announcements.filter(
            Q(title__icontains=q) | Q(excerpt__icontains=q) | Q(body__icontains=q)
        )
    if category_slug:
        announcements = announcements.filter(category__slug=category_slug)

    paginator = Paginator(announcements, 10)
    page = paginator.get_page(request.GET.get("page"))
    context = {
        "page_obj": page,
        "announcements": page.object_list,
        "categories": AnnouncementCategory.objects.all(),
        "q": q,
        "active_category": category_slug,
        "pinned": _base_queryset().filter(is_pinned=True)[:3],
        "meta_title": "E'lonlar",
        "meta_description": "Maktabning rasmiy e'lonlari va muhim xabarlari.",
        "canonical_path": request.path,
    }
    return render(request, "announcements/index.html", context)


def detail(request, slug):
    announcement = get_object_or_404(_base_queryset(), slug=slug)
    related = _base_queryset().exclude(pk=announcement.pk)[:3]
    context = {
        "announcement": announcement,
        "related": related,
        "meta_title": announcement.title,
        "meta_description": announcement.excerpt[:180],
        "canonical_path": request.path,
        "og_image": announcement.cover if announcement.cover and announcement.cover.public else None,
    }
    return render(request, "announcements/detail.html", context)


def category(request, slug):
    category_obj = get_object_or_404(AnnouncementCategory, slug=slug)
    announcements = _base_queryset().filter(category=category_obj)
    paginator = Paginator(announcements, 10)
    page = paginator.get_page(request.GET.get("page"))
    context = {
        "page_obj": page,
        "announcements": page.object_list,
        "category": category_obj,
        "meta_title": category_obj.name,
        "meta_description": f"{category_obj.name} bo'yicha maktab e'lonlari.",
        "canonical_path": request.path,
    }
    return render(request, "announcements/category.html", context)

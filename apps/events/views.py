from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .models import Event, EventCategory


def index(request):
    base = Event.objects.public().select_related("category", "image")
    q = request.GET.get("q", "").strip()
    if q:
        base = base.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(location__icontains=q))
    today = timezone.localdate()
    upcoming = base.filter(is_historical=False).filter(Q(start_date__gte=today) | Q(start_date__isnull=True))
    historical = base.filter(is_historical=True).order_by("-id")
    context = {
        "upcoming": upcoming,
        "historical": historical,
        "categories": EventCategory.objects.all(),
        "q": q,
        "meta_title": "Tadbirlar",
        "meta_description": "Maktabning tarixiy tashriflari, xalqaro uchrashuvlari va e'lon qilingan tadbirlari.",
        "canonical_path": request.path,
    }
    return render(request, "events/index.html", context)


def detail(request, slug):
    event = get_object_or_404(Event.objects.public().select_related("category", "image"), slug=slug)
    related = Event.objects.public().exclude(pk=event.pk)[:3]
    context = {
        "event": event,
        "related": related,
        "meta_title": event.title,
        "meta_description": (event.excerpt or event.description)[:180],
        "canonical_path": request.path,
        "og_image": event.image if event.image and event.image.public else None,
    }
    return render(request, "events/detail.html", context)


def archive(request):
    events = Event.objects.public().filter(is_historical=True).order_by("-id")
    context = {
        "events": events,
        "meta_title": "Tadbirlar arxivi",
        "meta_description": "Maktab tarixidagi uchrashuvlar va tashriflar arxivi.",
        "canonical_path": request.path,
    }
    return render(request, "events/archive.html", context)

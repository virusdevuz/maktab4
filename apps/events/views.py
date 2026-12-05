from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .calendar_utils import event_ics_lines, month_context, parse_month_params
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


def calendar_view(request):
    year, month = parse_month_params(request)
    context = {
        **month_context(year, month),
        "meta_title": "Tadbirlar kalendari",
        "meta_description": "Maktab tadbirlari va uchrashuvlari kalendari.",
        "canonical_path": request.path,
    }
    return render(request, "events/calendar.html", context)


def ics(request):
    events = (
        Event.objects.public()
        .exclude(start_date__isnull=True)
        .order_by("start_date", "title")
    )
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//4-maktab//Tadbirlar//UZ",
        "CALSCALE:GREGORIAN",
        "X-WR-CALNAME:4-maktab tadbirlari",
    ]
    for event in events:
        lines.extend(event_ics_lines(event, request))
    lines.append("END:VCALENDAR")
    response = HttpResponse(
        "\r\n".join(lines) + "\r\n",
        content_type="text/calendar; charset=utf-8",
    )
    response["Content-Disposition"] = 'inline; filename="4-maktab-tadbirlar.ics"'
    response["Cache-Control"] = "public, max-age=3600"
    return response

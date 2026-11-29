from django.db.models import Count, F, Q
from django.shortcuts import get_object_or_404, render

from .models import HistoricalEvent, HistoricalPeriod


def index(request):
    periods = HistoricalPeriod.objects.public().annotate(
        public_event_count=Count(
            "events",
            filter=Q(events__status="published")
            & Q(events__verification_status="verified")
            & Q(events__approval_status="approved"),
        )
    )
    events = HistoricalEvent.objects.public().select_related("period").order_by(
        F("year").asc(nulls_last=True), "sort_key", "title"
    )
    featured = events.filter(is_featured=True)[:3]
    period_slug = request.GET.get("davr", "").strip()
    active_period = None
    if period_slug:
        active_period = get_object_or_404(HistoricalPeriod.objects.public(), slug=period_slug)
        events = events.filter(period=active_period)
    context = {
        "periods": periods,
        "events": events,
        "featured": featured,
        "active_period": active_period,
        "meta_title": "Maktab tarixi",
        "meta_description": "1954-yildan bugunga qadar maktab tarixi, davrlar va muhim voqealar.",
        "canonical_path": request.path,
    }
    return render(request, "history/index.html", context)


def timeline(request):
    events = HistoricalEvent.objects.public().select_related("period").order_by(
        F("year").asc(nulls_last=True), "sort_key", "title"
    )
    years = (
        events.values("year")
        .annotate(total=Count("id"))
        .order_by(F("year").asc(nulls_last=True))
    )
    context = {
        "events": events,
        "years": years,
        "meta_title": "Vaqt chizig'i",
        "meta_description": "Maktab tarixining yillar bo'yicha to'liq vaqt chizig'i.",
        "canonical_path": request.path,
    }
    return render(request, "history/timeline.html", context)


def period_detail(request, slug):
    period = get_object_or_404(HistoricalPeriod.objects.public(), slug=slug)
    events = period.events.public().order_by("year", "sort_key", "title")
    context = {
        "period": period,
        "events": events,
        "meta_title": period.title,
        "meta_description": period.summary[:180],
        "canonical_path": request.path,
        "og_image": period.image if period.image and period.image.public else None,
    }
    return render(request, "history/period_detail.html", context)


def event_detail(request, slug):
    event = get_object_or_404(
        HistoricalEvent.objects.public().select_related("period", "image"), slug=slug
    )
    related = HistoricalEvent.objects.public().exclude(pk=event.pk).filter(year__range=(event.year - 5, event.year + 5))[:4] if event.year else HistoricalEvent.objects.public().exclude(pk=event.pk)[:4]
    context = {
        "event": event,
        "related": related,
        "meta_title": event.title,
        "meta_description": event.summary[:180],
        "canonical_path": request.path,
        "og_image": event.image if event.image and event.image.public else None,
    }
    return render(request, "history/event_detail.html", context)

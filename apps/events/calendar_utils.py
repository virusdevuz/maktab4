from __future__ import annotations

import calendar
from collections import defaultdict
from datetime import date, timedelta

from django.db.models import Q
from django.utils import timezone

from .models import Event


def month_context(year: int, month: int):
    first_day = date(year, month, 1)
    last_day = date(year, month, calendar.monthrange(year, month)[1])
    events = (
        Event.objects.public()
        .select_related("category")
        .exclude(start_date__isnull=True)
        .filter(
            Q(start_date__lte=last_day)
            & (Q(end_date__gte=first_day) | Q(end_date__isnull=True))
        )
    )
    by_day = defaultdict(list)
    for event in events:
        start = max(event.start_date, first_day)
        end = min(event.end_date or event.start_date, last_day)
        current = start
        while current <= end:
            by_day[current].append(event)
            current += timedelta(days=1)

    weeks = []
    for week in calendar.Calendar(firstweekday=0).monthdatescalendar(year, month):
        weeks.append(
            [
                {
                    "date": day,
                    "in_month": day.month == month,
                    "is_today": day == timezone.localdate(),
                    "events": by_day.get(day, []),
                }
                for day in week
            ]
        )
    previous_month = first_day - timedelta(days=1)
    next_month = last_day + timedelta(days=1)
    undated = (
        Event.objects.public()
        .filter(start_date__isnull=True)
        .exclude(date_text="")
        .order_by("date_text")[:8]
    )
    return {
        "year": year,
        "month": month,
        "first_day": first_day,
        "weeks": weeks,
        "previous_month": previous_month,
        "next_month": next_month,
        "undated": undated,
    }


def parse_month_params(request):
    today = timezone.localdate()
    try:
        year = int(request.GET.get("y", today.year))
        month = int(request.GET.get("m", today.month))
    except (TypeError, ValueError):
        year, month = today.year, today.month
    if month < 1 or month > 12:
        month = today.month
    if year < 1900 or year > 2200:
        year = today.year
    return year, month


def ics_escape(value):
    return (
        str(value or "")
        .replace("\\", "\\\\")
        .replace("\n", "\\n")
        .replace("\r", "")
        .replace(",", "\\,")
        .replace(";", "\\;")
    )


def event_ics_lines(event, request):
    start = event.start_date
    end = (event.end_date or event.start_date) + timedelta(days=1)
    url = request.build_absolute_uri(event.get_absolute_url())
    description = event.excerpt or event.description
    return [
        "BEGIN:VEVENT",
        f"UID:event-{event.pk}@4-school.uz",
        f"DTSTAMP:{timezone.now():%Y%m%dT%H%M%SZ}",
        f"DTSTART;VALUE=DATE:{start:%Y%m%d}",
        f"DTEND;VALUE=DATE:{end:%Y%m%d}",
        f"SUMMARY:{ics_escape(event.title)}",
        f"DESCRIPTION:{ics_escape(description)}",
        f"LOCATION:{ics_escape(event.location)}",
        f"URL:{url}",
        "END:VEVENT",
    ]

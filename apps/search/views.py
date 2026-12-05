"""Global search over public, verified and approved content only."""
from __future__ import annotations

from difflib import SequenceMatcher

from django.db.models import Q
from django.shortcuts import render
from django.utils.translation import get_language

from apps.achievements.models import Achievement
from apps.analytics.models import SearchQueryLog
from apps.announcements.models import Announcement
from apps.events.models import Event
from apps.gallery.models import GalleryAlbum
from apps.history.models import HistoricalEvent, HistoricalPeriod
from apps.leadership.models import LeadershipProfile
from apps.library.models import ArchiveDocument
from apps.news.models import NewsArticle
from apps.partnerships.models import InternationalProject, Partnership
from apps.school.models import EducationalDirection, SchoolFact
from apps.teachers.models import TeacherProfile
from apps.core.utils import plain_excerpt


TYPE_LABELS = {
    "all": "Barchasi",
    "history": "Tarix",
    "people": "Insonlar",
    "education": "Ta'lim",
    "achievements": "Yutuqlar",
    "international": "Xalqaro",
    "life": "Hayot",
    "announcements": "E'lonlar",
    "resources": "Resurslar",
}


def _score(title, query):
    title_value = (title or "").lower()
    query_value = query.lower()
    if title_value == query_value:
        return 4
    if title_value.startswith(query_value):
        return 3
    if query_value in title_value:
        return 2
    return 1


def _object_year(obj):
    for field in ("year", "start_year", "publication_year", "graduation_year"):
        value = getattr(obj, field, None)
        if value:
            try:
                return int(value)
            except (TypeError, ValueError):
                pass
    published_at = getattr(obj, "published_at", None)
    if published_at:
        return published_at.year
    start_date = getattr(obj, "start_date", None)
    if start_date:
        return start_date.year
    return None


def _hit(kind, title, url, summary="", meta="", score=0, year=None):
    return {
        "kind": kind,
        "title": title,
        "url": url,
        "summary": plain_excerpt(summary, 220),
        "meta": meta,
        "score": score,
        "year": year,
    }


def _add(results, kind, obj, title, summary="", meta="", url=None):
    results.append(
        _hit(
            kind,
            title,
            url or obj.get_absolute_url(),
            summary,
            meta,
            year=_object_year(obj),
        )
    )


def _fuzzy_results(query):
    """A small offline fallback for common typos; only runs when nothing matched."""
    candidates = []
    for model, field in (
        (HistoricalEvent, "title"),
        (HistoricalPeriod, "title"),
        (NewsArticle, "title"),
        (Announcement, "title"),
        (Event, "title"),
        (TeacherProfile, "full_name"),
        (LeadershipProfile, "full_name"),
        (Achievement, "title"),
    ):
        try:
            objects = model.objects.public()[:200]
        except Exception:
            continue
        for obj in objects:
            title = getattr(obj, field, "")
            if title:
                candidates.append(
                    (
                        SequenceMatcher(
                            None, query.lower(), title.lower()
                        ).ratio(),
                        obj,
                        title,
                    )
                )
    candidates.sort(key=lambda item: item[0], reverse=True)
    results = []
    for ratio, obj, title in candidates:
        if ratio < 0.72:
            break
        url = getattr(obj, "get_absolute_url", lambda: "")()
        if not url:
            continue
        results.append(
            _hit(
                "Yaqin natija",
                title,
                url,
                score=0,
                year=_object_year(obj),
            )
        )
        if len(results) >= 5:
            break
    return results


def search(request):
    q = request.GET.get("q", "").strip()[:120]
    kind = request.GET.get("turi", "all")
    if kind not in TYPE_LABELS:
        kind = "all"
    year_value = request.GET.get("yil", "").strip()
    try:
        year_filter = int(year_value) if year_value else None
    except ValueError:
        year_filter = None
    results = []
    if q:
        if kind in ("all", "history"):
            for obj in HistoricalEvent.objects.public().filter(
                Q(title__icontains=q)
                | Q(summary__icontains=q)
                | Q(body__icontains=q)
                | Q(date_text__icontains=q)
            )[:12]:
                _add(
                    results,
                    "Tarix",
                    obj,
                    obj.title,
                    obj.summary,
                    obj.date_text or (f"{obj.year}-yil" if obj.year else ""),
                )
            for obj in HistoricalPeriod.objects.public().filter(
                Q(title__icontains=q)
                | Q(subtitle__icontains=q)
                | Q(summary__icontains=q)
            )[:6]:
                _add(results, "Davr", obj, obj.title, obj.summary)
        if kind in ("all", "people"):
            for obj in LeadershipProfile.objects.public().filter(
                Q(full_name__icontains=q)
                | Q(original_name__icontains=q)
                | Q(biography__icontains=q)
            )[:8]:
                _add(
                    results,
                    "Rahbar",
                    obj,
                    obj.full_name,
                    obj.biography,
                    obj.period_text,
                )
            for obj in TeacherProfile.objects.public().filter(
                Q(full_name__icontains=q)
                | Q(original_name__icontains=q)
                | Q(biography__icontains=q)
            )[:10]:
                _add(
                    results,
                    "Ustoz",
                    obj,
                    obj.full_name,
                    obj.biography,
                    obj.years_text,
                )
        if kind in ("all", "education"):
            for obj in EducationalDirection.objects.public().filter(
                Q(title__icontains=q)
                | Q(summary__icontains=q)
                | Q(description__icontains=q)
            )[:6]:
                _add(
                    results,
                    "Ta'lim",
                    obj,
                    obj.title,
                    obj.summary,
                    obj.grades,
                )
            for obj in SchoolFact.objects.public().filter(
                Q(label__icontains=q) | Q(note__icontains=q)
            )[:6]:
                _add(
                    results,
                    "Fakt",
                    obj,
                    obj.label,
                    obj.note,
                    f"{obj.value} {obj.unit}".strip(),
                    url="/maktab/faktlar/",
                )
        if kind in ("all", "achievements"):
            for obj in Achievement.objects.public().filter(
                Q(title__icontains=q)
                | Q(description__icontains=q)
                | Q(result__icontains=q)
            )[:10]:
                _add(
                    results,
                    "Yutuq",
                    obj,
                    obj.title,
                    obj.description,
                    obj.date_text or (f"{obj.year}-yil" if obj.year else ""),
                )
        if kind in ("all", "international"):
            for obj in Partnership.objects.public().filter(
                Q(name__icontains=q)
                | Q(original_name__icontains=q)
                | Q(summary__icontains=q)
                | Q(city__icontains=q)
            )[:8]:
                _add(
                    results,
                    "Hamkor",
                    obj,
                    obj.name,
                    obj.summary,
                    obj.city,
                )
            for obj in InternationalProject.objects.public().filter(
                Q(title__icontains=q)
                | Q(summary__icontains=q)
                | Q(description__icontains=q)
            )[:8]:
                _add(
                    results,
                    "Loyiha",
                    obj,
                    obj.title,
                    obj.summary,
                    obj.period_text,
                )
        if kind in ("all", "life"):
            for obj in NewsArticle.objects.public().filter(
                Q(title__icontains=q)
                | Q(excerpt__icontains=q)
                | Q(body__icontains=q)
            )[:8]:
                _add(
                    results,
                    "Yangilik",
                    obj,
                    obj.title,
                    obj.excerpt,
                )
            for obj in Event.objects.public().filter(
                Q(title__icontains=q)
                | Q(description__icontains=q)
                | Q(location__icontains=q)
            )[:8]:
                _add(
                    results,
                    "Tadbir",
                    obj,
                    obj.title,
                    obj.excerpt or obj.description,
                    obj.date_text,
                )
            for obj in GalleryAlbum.objects.public().filter(
                Q(title__icontains=q) | Q(description__icontains=q)
            )[:6]:
                _add(
                    results,
                    "Albom",
                    obj,
                    obj.title,
                    obj.description,
                    obj.year_text,
                )
        if kind in ("all", "life", "announcements"):
            for obj in Announcement.objects.public().filter(
                Q(title__icontains=q)
                | Q(excerpt__icontains=q)
                | Q(body__icontains=q)
            )[:8]:
                _add(
                    results,
                    "E'lon xabari",
                    obj,
                    obj.title,
                    obj.excerpt,
                )
        if kind in ("all", "resources"):
            for obj in ArchiveDocument.objects.public().filter(
                Q(title__icontains=q)
                | Q(author__icontains=q)
                | Q(summary__icontains=q)
            )[:8]:
                _add(
                    results,
                    "Kutubxona",
                    obj,
                    obj.title,
                    obj.summary,
                    obj.author,
                )

        if year_filter:
            results = [hit for hit in results if hit["year"] == year_filter]
        for hit in results:
            hit["score"] = _score(hit["title"], q)
        results.sort(key=lambda item: item["score"], reverse=True)
        if not results and len(q) >= 4:
            results = _fuzzy_results(q)
            if year_filter:
                results = [
                    hit for hit in results if hit["year"] == year_filter
                ]
        try:
            SearchQueryLog.objects.create(
                query=q[:300],
                language=get_language() or "uz",
                results_count=len(results),
            )
        except Exception:
            pass

    context = {
        "q": q,
        "results": results,
        "result_count": len(results),
        "active_type": kind,
        "year": year_value,
        "type_labels": TYPE_LABELS,
        "meta_title": "Qidiruv" if not q else f"Qidiruv: {q}",
        "meta_description": "Maktab sayti bo'ylab qidiruv.",
        "canonical_path": request.path,
        "noindex": True,
    }
    return render(request, "search/results.html", context)

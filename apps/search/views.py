"""Global search over public, verified and approved content only."""
from __future__ import annotations

from django.db.models import Q
from django.shortcuts import render

from apps.achievements.models import Achievement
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
    "resources": "Resurslar",
}


def _hit(kind, title, url, summary="", meta=""):
    return {"kind": kind, "title": title, "url": url, "summary": plain_excerpt(summary, 220), "meta": meta}


def search(request):
    q = request.GET.get("q", "").strip()[:120]
    kind = request.GET.get("turi", "all")
    if kind not in TYPE_LABELS:
        kind = "all"
    results = []
    if q:
        if kind in ("all", "history"):
            for obj in HistoricalEvent.objects.public().filter(
                Q(title__icontains=q) | Q(summary__icontains=q) | Q(body__icontains=q) | Q(date_text__icontains=q)
            )[:12]:
                results.append(_hit("Tarix", obj.title, obj.get_absolute_url(), obj.summary, obj.date_text or (f"{obj.year}-yil" if obj.year else "")))
            for obj in HistoricalPeriod.objects.public().filter(
                Q(title__icontains=q) | Q(subtitle__icontains=q) | Q(summary__icontains=q)
            )[:6]:
                results.append(_hit("Davr", obj.title, obj.get_absolute_url(), obj.summary, ""))
        if kind in ("all", "people"):
            for obj in LeadershipProfile.objects.public().filter(
                Q(full_name__icontains=q) | Q(original_name__icontains=q) | Q(biography__icontains=q)
            )[:8]:
                results.append(_hit("Rahbar", obj.full_name, obj.get_absolute_url(), obj.biography, obj.period_text))
            for obj in TeacherProfile.objects.public().filter(
                Q(full_name__icontains=q) | Q(original_name__icontains=q) | Q(biography__icontains=q)
            )[:10]:
                results.append(_hit("Ustoz", obj.full_name, obj.get_absolute_url(), obj.biography, obj.years_text))
        if kind in ("all", "education"):
            for obj in EducationalDirection.objects.public().filter(
                Q(title__icontains=q) | Q(summary__icontains=q) | Q(description__icontains=q)
            )[:6]:
                results.append(_hit("Ta'lim", obj.title, obj.get_absolute_url(), obj.summary, obj.grades))
            for obj in SchoolFact.objects.public().filter(Q(label__icontains=q) | Q(note__icontains=q))[:6]:
                results.append(_hit("Fakt", obj.label, "/maktab/faktlar/", obj.note, f"{obj.value} {obj.unit}".strip()))
        if kind in ("all", "achievements"):
            for obj in Achievement.objects.public().filter(
                Q(title__icontains=q) | Q(description__icontains=q) | Q(result__icontains=q)
            )[:10]:
                results.append(_hit("Yutuq", obj.title, obj.get_absolute_url(), obj.description, obj.date_text or (f"{obj.year}-yil" if obj.year else "")))
        if kind in ("all", "international"):
            for obj in Partnership.objects.public().filter(
                Q(name__icontains=q) | Q(original_name__icontains=q) | Q(summary__icontains=q) | Q(city__icontains=q)
            )[:8]:
                results.append(_hit("Hamkor", obj.name, obj.get_absolute_url(), obj.summary, obj.city))
            for obj in InternationalProject.objects.public().filter(
                Q(title__icontains=q) | Q(summary__icontains=q) | Q(description__icontains=q)
            )[:8]:
                results.append(_hit("Loyiha", obj.title, obj.get_absolute_url(), obj.summary, obj.period_text))
        if kind in ("all", "life"):
            for obj in NewsArticle.objects.public().filter(Q(title__icontains=q) | Q(excerpt__icontains=q) | Q(body__icontains=q))[:8]:
                results.append(_hit("Yangilik", obj.title, obj.get_absolute_url(), obj.excerpt, ""))
            for obj in Announcement.objects.public().filter(
                Q(title__icontains=q) | Q(excerpt__icontains=q) | Q(body__icontains=q)
            )[:8]:
                results.append(_hit("E'lon", obj.title, obj.get_absolute_url(), obj.excerpt, ""))
            for obj in Event.objects.public().filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(location__icontains=q))[:8]:
                results.append(_hit("Tadbir", obj.title, obj.get_absolute_url(), obj.excerpt or obj.description, obj.date_text))
            for obj in GalleryAlbum.objects.public().filter(Q(title__icontains=q) | Q(description__icontains=q))[:6]:
                results.append(_hit("Albom", obj.title, obj.get_absolute_url(), obj.description, obj.year_text))
        if kind in ("all", "resources"):
            for obj in ArchiveDocument.objects.public().filter(Q(title__icontains=q) | Q(author__icontains=q) | Q(summary__icontains=q))[:8]:
                results.append(_hit("Kutubxona", obj.title, obj.get_absolute_url(), obj.summary, obj.author))
    context = {
        "q": q,
        "results": results,
        "result_count": len(results),
        "active_type": kind,
        "type_labels": TYPE_LABELS,
        "meta_title": "Qidiruv" if not q else f"Qidiruv: {q}",
        "meta_description": "Maktab sayti bo'ylab qidiruv.",
        "canonical_path": request.path,
        "noindex": True,
    }
    return render(request, "search/results.html", context)

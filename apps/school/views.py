from django.http import Http404
from django.shortcuts import get_object_or_404, render

from apps.history.models import HistoricalEvent
from apps.leadership.models import LeadershipProfile
from apps.partnerships.models import Partnership

from .models import Department, EducationalDirection, SchoolFact, SchoolProfile, Subject


def index(request):
    profile = SchoolProfile.load()
    facts = SchoolFact.objects.public()
    directions = EducationalDirection.objects.public()
    departments = Department.objects.filter(is_public=True)
    subjects = Subject.objects.all()
    milestones = HistoricalEvent.objects.public().filter(is_featured=True)[:5]
    partners = Partnership.objects.public()[:4]
    context = {
        "profile": profile,
        "facts": facts,
        "directions": directions,
        "departments": departments,
        "subjects": subjects,
        "milestones": milestones,
        "partners": partners,
        "meta_title": "Maktab haqida",
        "meta_description": "Buxoro shahridagi 4-son umumta'lim maktabining profili, tarixi va ta'lim yo'nalishlari.",
        "canonical_path": request.path,
    }
    return render(request, "school/index.html", context)


def education(request):
    directions = EducationalDirection.objects.public()
    departments = Department.objects.filter(is_public=True)
    subjects = Subject.objects.all()
    context = {
        "directions": directions,
        "departments": departments,
        "subjects": subjects,
        "meta_title": "Ta'lim",
        "meta_description": "Nemis va ingliz tillari, tabiiy fanlar va amaliy ko'nikmalar bo'yicha ta'lim yo'nalishlari.",
        "canonical_path": request.path,
    }
    return render(request, "school/education.html", context)


def direction_detail(request, slug):
    direction = get_object_or_404(EducationalDirection.objects.public(), slug=slug)
    related = EducationalDirection.objects.public().exclude(pk=direction.pk)[:3]
    context = {
        "direction": direction,
        "related": related,
        "meta_title": direction.title,
        "meta_description": direction.summary[:180],
        "canonical_path": request.path,
        "og_image": direction.image if direction.image and direction.image.public else None,
    }
    return render(request, "school/direction_detail.html", context)


def facts(request):
    facts = SchoolFact.objects.public()
    profile = SchoolProfile.load()
    context = {
        "facts": facts,
        "profile": profile,
        "meta_title": "Tasdiqlangan faktlar",
        "meta_description": "Manbalar bilan tasdiqlangan maktab faktlari.",
        "canonical_path": request.path,
    }
    return render(request, "school/facts.html", context)

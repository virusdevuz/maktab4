from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import InternationalProject, Partnership


def index(request):
    partners = Partnership.objects.public().select_related("image")
    projects = InternationalProject.objects.public().select_related("partner")[:4]
    country = request.GET.get("davlat", "").strip()
    if country:
        partners = partners.filter(country_code=country.upper())
    context = {
        "partners": partners,
        "projects": projects,
        "total": partners.count(),
        "active_country": country.upper(),
        "meta_title": "Xalqaro hamkorlik",
        "meta_description": "Bonn, Axen va Toshkentdagi hamkorlar bilan nemis tili, ekologiya va madaniyat loyihalari.",
        "canonical_path": request.path,
    }
    return render(request, "partnerships/index.html", context)


def detail(request, slug):
    partner = get_object_or_404(Partnership.objects.public().select_related("image"), slug=slug)
    projects = partner.projects.public()
    context = {
        "partner": partner,
        "projects": projects,
        "meta_title": partner.name,
        "meta_description": partner.summary[:180],
        "canonical_path": request.path,
        "og_image": partner.image if partner.image and partner.image.public else None,
    }
    return render(request, "partnerships/detail.html", context)


def projects(request):
    projects_qs = InternationalProject.objects.public().select_related("partner")
    context = {
        "projects": projects_qs,
        "total": projects_qs.count(),
        "meta_title": "Xalqaro loyihalar",
        "meta_description": "Maktabning xalqaro ta'lim va ekologiya loyihalari.",
        "canonical_path": request.path,
    }
    return render(request, "partnerships/projects.html", context)


def project_detail(request, slug):
    project = get_object_or_404(InternationalProject.objects.public().select_related("partner", "image"), slug=slug)
    context = {
        "project": project,
        "meta_title": project.title,
        "meta_description": project.summary[:180],
        "canonical_path": request.path,
        "og_image": project.image if project.image and project.image.public else None,
    }
    return render(request, "partnerships/project_detail.html", context)

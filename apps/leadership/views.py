from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import LeadershipProfile


def index(request):
    profiles = LeadershipProfile.objects.public()
    q = request.GET.get("q", "").strip()
    if q:
        profiles = profiles.filter(
            Q(full_name__icontains=q) | Q(original_name__icontains=q) | Q(role_detail__icontains=q)
        )
    current = profiles.filter(is_current=True)
    directors = profiles.filter(role=LeadershipProfile.Role.DIRECTOR)
    deputies = profiles.exclude(role=LeadershipProfile.Role.DIRECTOR)
    context = {
        "current": current,
        "directors": directors,
        "deputies": deputies,
        "q": q,
        "total": profiles.count(),
        "meta_title": "Rahbariyat arxivi",
        "meta_description": "Maktabning 1954-yildan bugunga qadar rahbarlari va direktor o'rinbosarlari arxivi.",
        "canonical_path": request.path,
    }
    return render(request, "leadership/index.html", context)


def detail(request, slug):
    profile = get_object_or_404(LeadershipProfile.objects.public(), slug=slug)
    others = LeadershipProfile.objects.public().filter(role=profile.role).exclude(pk=profile.pk)[:4]
    context = {
        "profile": profile,
        "others": others,
        "meta_title": profile.full_name,
        "meta_description": profile.biography[:180] or f"{profile.full_name} — maktab rahbari.",
        "canonical_path": request.path,
        "og_image": profile.image if profile.image and profile.image.public else None,
    }
    return render(request, "leadership/detail.html", context)

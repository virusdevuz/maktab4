from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import GraduateProfile


def index(request):
    graduates = GraduateProfile.objects.public()
    q = request.GET.get("q", "").strip()
    if q:
        graduates = graduates.filter(
            Q(full_name__icontains=q) | Q(profession__icontains=q) | Q(workplace__icontains=q)
        )
    featured = graduates.filter(is_featured=True)
    context = {
        "graduates": graduates,
        "featured": featured,
        "q": q,
        "total": graduates.count(),
        "meta_title": "Bitiruvchilar",
        "meta_description": "Maktab bitiruvchilari — fan, ta'lim, davlat boshqaruvi va madaniyat sohasidagi insonlar.",
        "canonical_path": request.path,
    }
    return render(request, "graduates/index.html", context)


def detail(request, slug):
    graduate = get_object_or_404(GraduateProfile.objects.public(), slug=slug)
    others = GraduateProfile.objects.public().exclude(pk=graduate.pk)[:4]
    context = {
        "graduate": graduate,
        "others": others,
        "meta_title": graduate.full_name,
        "meta_description": graduate.biography[:180] or f"{graduate.full_name} — maktab bitiruvchisi.",
        "canonical_path": request.path,
    }
    return render(request, "graduates/detail.html", context)

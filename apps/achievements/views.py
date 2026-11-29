from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render

from .models import Achievement, AchievementCategory


def index(request):
    achievements = Achievement.objects.public().select_related("category")
    q = request.GET.get("q", "").strip()
    level = request.GET.get("daraja", "").strip()
    category_slug = request.GET.get("turkum", "").strip()
    year = request.GET.get("yil", "").strip()
    if q:
        achievements = achievements.filter(
            Q(title__icontains=q) | Q(description__icontains=q) | Q(result__icontains=q)
        )
    if level in Achievement.Level.values:
        achievements = achievements.filter(level=level)
    if category_slug:
        achievements = achievements.filter(category__slug=category_slug)
    if year.isdigit():
        achievements = achievements.filter(year=int(year))
    categories = AchievementCategory.objects.annotate(
        public_count=Count(
            "achievements",
            filter=Q(achievements__status="published")
            & Q(achievements__verification_status="verified")
            & Q(achievements__approval_status="approved"),
        )
    )
    years = (
        Achievement.objects.public()
        .exclude(year__isnull=True)
        .values_list("year", flat=True)
        .distinct()
        .order_by("-year")
    )
    paginator = Paginator(achievements, 12)
    page = paginator.get_page(request.GET.get("page"))
    context = {
        "page_obj": page,
        "achievements": page.object_list,
        "categories": categories,
        "years": years,
        "levels": Achievement.Level.choices,
        "q": q,
        "active_level": level,
        "active_category": category_slug,
        "active_year": year,
        "total": paginator.count,
        "featured": Achievement.objects.public().filter(is_featured=True)[:3],
        "meta_title": "Yutuqlar",
        "meta_description": "Maktab o'quvchilari va jamoasining fan, sport, ijod va xalqaro tanlovlardagi yutuqlari.",
        "canonical_path": request.path,
    }
    return render(request, "achievements/index.html", context)


def detail(request, slug):
    achievement = get_object_or_404(Achievement.objects.public().select_related("category", "image"), slug=slug)
    related = Achievement.objects.public().filter(category=achievement.category).exclude(pk=achievement.pk)[:4]
    context = {
        "achievement": achievement,
        "related": related,
        "meta_title": achievement.title,
        "meta_description": achievement.description[:180],
        "canonical_path": request.path,
        "og_image": achievement.image if achievement.image and achievement.image.public else None,
    }
    return render(request, "achievements/detail.html", context)

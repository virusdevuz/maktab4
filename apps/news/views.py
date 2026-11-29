from django.core.paginator import Paginator
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, render

from .models import NewsArticle, NewsCategory, Tag


def _base_queryset():
    return NewsArticle.objects.public().select_related("category", "cover")


def index(request):
    articles = _base_queryset()
    q = request.GET.get("q", "").strip()
    category_slug = request.GET.get("kategoriya", "").strip()
    if q:
        articles = articles.filter(Q(title__icontains=q) | Q(excerpt__icontains=q) | Q(body__icontains=q))
    if category_slug:
        articles = articles.filter(category__slug=category_slug)
    categories = NewsCategory.objects.all()
    paginator = Paginator(articles, 9)
    page = paginator.get_page(request.GET.get("page"))
    context = {
        "page_obj": page,
        "articles": page.object_list,
        "categories": categories,
        "q": q,
        "active_category": category_slug,
        "featured": _base_queryset().filter(is_featured=True)[:3],
        "meta_title": "Yangiliklar",
        "meta_description": "Maktab hayoti, xalqaro loyihalar va e'lonlar.",
        "canonical_path": request.path,
    }
    return render(request, "news/index.html", context)


def detail(request, slug):
    article = get_object_or_404(_base_queryset(), slug=slug)
    NewsArticle.objects.filter(pk=article.pk).update(views_count=F("views_count") + 1)
    related = _base_queryset().exclude(pk=article.pk)[:3]
    context = {
        "article": article,
        "related": related,
        "meta_title": article.title,
        "meta_description": article.excerpt[:180],
        "canonical_path": request.path,
        "og_image": article.cover if article.cover and article.cover.public else None,
    }
    return render(request, "news/detail.html", context)


def category(request, slug):
    category_obj = get_object_or_404(NewsCategory, slug=slug)
    articles = _base_queryset().filter(category=category_obj)
    paginator = Paginator(articles, 9)
    page = paginator.get_page(request.GET.get("page"))
    context = {
        "page_obj": page,
        "articles": page.object_list,
        "category": category_obj,
        "meta_title": category_obj.name,
        "meta_description": f"{category_obj.name} bo'yicha maktab yangiliklari.",
        "canonical_path": request.path,
    }
    return render(request, "news/category.html", context)


def tag(request, slug):
    tag_obj = get_object_or_404(Tag, slug=slug)
    articles = _base_queryset().filter(tags=tag_obj)
    context = {
        "articles": articles,
        "tag": tag_obj,
        "meta_title": f"#{tag_obj.name}",
        "meta_description": f"{tag_obj.name} tegi bo'yicha materiallar.",
        "canonical_path": request.path,
    }
    return render(request, "news/tag.html", context)


def archive(request):
    articles = _base_queryset()
    context = {
        "articles": articles,
        "meta_title": "Yangiliklar arxivi",
        "meta_description": "Barcha e'lon qilingan yangiliklar arxivi.",
        "canonical_path": request.path,
    }
    return render(request, "news/archive.html", context)

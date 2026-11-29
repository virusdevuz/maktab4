from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import ArchiveDocument


def index(request):
    documents = ArchiveDocument.objects.public()
    q = request.GET.get("q", "").strip()
    category = request.GET.get("turkum", "").strip()
    if q:
        documents = documents.filter(Q(title__icontains=q) | Q(author__icontains=q) | Q(summary__icontains=q))
    if category in ArchiveDocument.Category.values:
        documents = documents.filter(category=category)
    context = {
        "documents": documents,
        "categories": ArchiveDocument.Category.choices,
        "active_category": category,
        "q": q,
        "total": documents.count(),
        "meta_title": "Kutubxona va arxiv",
        "meta_description": "Maktab tarixiga oid nashrlar, xotiralar va metodik materiallar.",
        "canonical_path": request.path,
    }
    return render(request, "library/index.html", context)


def detail(request, slug):
    document = get_object_or_404(ArchiveDocument.objects.public(), slug=slug)
    related = ArchiveDocument.objects.public().exclude(pk=document.pk)[:4]
    context = {
        "document": document,
        "related": related,
        "meta_title": document.title,
        "meta_description": document.summary[:180],
        "canonical_path": request.path,
        "og_image": document.cover if document.cover and document.cover.public else None,
    }
    return render(request, "library/detail.html", context)

from django.shortcuts import get_object_or_404, render

from .models import PublicDocument


def index(request):
    documents = PublicDocument.objects.public()
    category = request.GET.get("turkum", "").strip()
    if category in PublicDocument.Category.values:
        documents = documents.filter(category=category)
    context = {
        "documents": documents,
        "categories": PublicDocument.Category.choices,
        "active_category": category,
        "total": documents.count(),
        "meta_title": "Ommaviy hujjatlar",
        "meta_description": "Maktabning ochiq hujjatlari: nizom, siyosatlar, hisobotlar va buyruqlar.",
        "canonical_path": request.path,
    }
    return render(request, "documents/index.html", context)


def detail(request, slug):
    document = get_object_or_404(PublicDocument.objects.public(), slug=slug)
    context = {
        "document": document,
        "meta_title": document.title,
        "meta_description": document.description[:180],
        "canonical_path": request.path,
    }
    return render(request, "documents/detail.html", context)

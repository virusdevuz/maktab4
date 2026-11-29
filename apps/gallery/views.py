from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render

from apps.core.models import MediaAsset

from .models import GalleryAlbum, GalleryImage


def _public_images():
    return GalleryImage.objects.filter(
        asset__is_public=True,
        asset__review_status=MediaAsset.ReviewStatus.APPROVED,
        asset__publication_approval="approved",
        album__status="published",
        album__verification_status="verified",
        album__approval_status="approved",
    ).select_related("asset", "album")


def index(request):
    albums = GalleryAlbum.objects.public().annotate(
        public_count=Count(
            "images",
            filter=Q(images__asset__is_public=True)
            & Q(images__asset__review_status="approved")
            & Q(images__asset__publication_approval="approved"),
        )
    )
    category = request.GET.get("turkum", "").strip()
    if category in GalleryAlbum.Category.values:
        albums = albums.filter(category=category)
    context = {
        "albums": albums,
        "categories": GalleryAlbum.Category.choices,
        "active_category": category,
        "total_albums": albums.count(),
        "total_images": _public_images().count(),
        "meta_title": "Galereya",
        "meta_description": "Maktab tarixi, binosi, tadbirlari va xalqaro hamkorligidan fotoarxiv.",
        "canonical_path": request.path,
    }
    return render(request, "gallery/index.html", context)


def album_detail(request, slug):
    album = get_object_or_404(GalleryAlbum.objects.public(), slug=slug)
    images = album.public_images()
    others = GalleryAlbum.objects.public().exclude(pk=album.pk)[:4]
    context = {
        "album": album,
        "images": images,
        "others": others,
        "meta_title": album.title,
        "meta_description": album.description[:180],
        "canonical_path": request.path,
        "og_image": album.cover if album.cover and album.cover.public else None,
    }
    return render(request, "gallery/album_detail.html", context)


def photos(request):
    images = _public_images()
    category = request.GET.get("turkum", "").strip()
    if category in GalleryAlbum.Category.values:
        images = images.filter(album__category=category)
    context = {
        "images": images,
        "categories": GalleryAlbum.Category.choices,
        "active_category": category,
        "total": images.count(),
        "meta_title": "Barcha suratlar",
        "meta_description": "Tasdiqlangan va nashrga ruxsat berilgan fotoarxiv.",
        "canonical_path": request.path,
    }
    return render(request, "gallery/photos.html", context)

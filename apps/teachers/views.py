from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render

from apps.school.models import Subject

from .models import TeacherProfile


def index(request):
    teachers = TeacherProfile.objects.public()
    q = request.GET.get("q", "").strip()
    status = request.GET.get("holat", "").strip()
    subject_slug = request.GET.get("fan", "").strip()
    if q:
        teachers = teachers.filter(
            Q(full_name__icontains=q)
            | Q(original_name__icontains=q)
            | Q(position__icontains=q)
            | Q(biography__icontains=q)
        )
    if status in TeacherProfile.Status.values:
        teachers = teachers.filter(teacher_status=status)
    if subject_slug:
        teachers = teachers.filter(subject__slug=subject_slug)
    counts = (
        TeacherProfile.objects.public()
        .values("teacher_status")
        .annotate(total=Count("id"))
    )
    subjects = Subject.objects.filter(teachers__teacher_status__isnull=False).distinct()
    context = {
        "teachers": teachers.select_related("subject", "image"),
        "subjects": subjects,
        "q": q,
        "active_status": status,
        "active_subject": subject_slug,
        "status_counts": {row["teacher_status"]: row["total"] for row in counts},
        "total": teachers.count(),
        "meta_title": "Ustozlar arxivi",
        "meta_description": "Maktab tarixida iz qoldirgan ustozlar, ularning xotiralari va hissalari.",
        "canonical_path": request.path,
    }
    return render(request, "teachers/index.html", context)


def detail(request, slug):
    teacher = get_object_or_404(TeacherProfile.objects.public().select_related("subject", "image"), slug=slug)
    others = TeacherProfile.objects.public().exclude(pk=teacher.pk)[:4]
    context = {
        "teacher": teacher,
        "others": others,
        "meta_title": teacher.full_name,
        "meta_description": (teacher.biography or teacher.contribution)[:180],
        "canonical_path": request.path,
        "og_image": teacher.image if teacher.image and teacher.image.public else None,
    }
    return render(request, "teachers/detail.html", context)

"""Forms used by the custom editorial dashboard."""
from __future__ import annotations

from django import forms
from django.utils import timezone
from django.utils.text import slugify

from apps.achievements.models import Achievement
from apps.announcements.models import Announcement, AnnouncementCategory
from apps.core.models import (
    ApprovalStatus,
    MediaAsset,
    PublicationStatus,
    VerificationStatus,
)
from apps.events.models import Event
from apps.gallery.models import GalleryAlbum, GalleryImage
from apps.leadership.models import LeadershipProfile
from apps.library.models import ArchiveDocument
from apps.news.models import NewsArticle
from apps.teachers.models import TeacherProfile


class ContentAdminForm(forms.ModelForm):
    """ModelForm with an upload field for the related MediaAsset.

    The public models store images as ``MediaAsset`` foreign keys. Editors
    should not have to create a media record first, so this form accepts a
    normal image upload and creates an approved public asset behind the scenes.
    """

    image_upload = forms.ImageField(
        required=False,
        label="Yangi rasm yuklash",
        help_text="JPG, PNG yoki WebP. Yuklangan rasm saytda darhol ko'rinadi.",
    )
    image_alt = forms.CharField(
        required=False,
        max_length=300,
        label="Rasm izohi (alt matn)",
        help_text="Ko'rish qobiliyati cheklangan foydalanuvchilar uchun qisqa izoh.",
    )
    media_field = "image"

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                continue
            field.widget.attrs.setdefault("class", "field")
        if self.instance and self.instance.pk:
            asset = getattr(self.instance, self.media_field, None)
            if asset:
                self.fields["image_upload"].help_text = (
                    f"Hozirgi rasm: {asset}. Yangi rasm yuklasangiz, u almashtiriladi."
                )

    def _unique_slug(self, obj):
        base = slugify(
            getattr(obj, "title", "") or getattr(obj, "full_name", "") or str(obj)
        )[:200]
        candidate = base or "yozuv"
        index = 2
        Model = obj.__class__
        while Model.objects.filter(slug=candidate).exclude(pk=obj.pk).exists():
            candidate = f"{base}-{index}"
            index += 1
        return candidate

    def save(self, commit=True):
        obj = super().save(commit=False)
        upload = self.cleaned_data.get("image_upload")
        if upload:
            alt = self.cleaned_data.get("image_alt") or str(obj)
            asset = MediaAsset(
                file=upload,
                original_filename=getattr(upload, "name", "")[:255],
                alt_text=alt[:300],
                caption=alt,
                credit="Maktab arxivi",
                is_public=True,
                review_status=MediaAsset.ReviewStatus.APPROVED,
                publication_approval=ApprovalStatus.APPROVED,
            )
            asset.save()
            asset.compute_hash()
            asset.save(update_fields=["sha256", "width", "height"])
            setattr(obj, self.media_field, asset)

        # New and edited records from this panel are published immediately.
        obj.status = PublicationStatus.PUBLISHED
        obj.verification_status = VerificationStatus.VERIFIED
        obj.approval_status = ApprovalStatus.APPROVED
        obj.published_at = obj.published_at or timezone.now()
        obj.verified_at = obj.verified_at or timezone.now()
        obj.approved_at = obj.approved_at or timezone.now()
        if self.user is not None and getattr(self.user, "is_authenticated", False):
            obj.verified_by = obj.verified_by or self.user
            obj.approved_by = obj.approved_by or self.user
        if not obj.source_note:
            author = self.user.get_username() if self.user is not None else "admin"
            obj.source_note = f"Admin panel orqali qo‘lda kiritildi ({author})."
        if hasattr(obj, "slug") and not obj.slug:
            obj.slug = self._unique_slug(obj)
        if commit:
            obj.save()
            self.save_m2m()
        return obj


class LeadershipForm(ContentAdminForm):
    class Meta:
        model = LeadershipProfile
        fields = [
            "full_name",
            "role",
            "role_detail",
            "start_year",
            "end_year",
            "period_text",
            "biography",
            "contribution",
            "is_current",
            "order",
            "source_note",
        ]
        widgets = {
            "biography": forms.Textarea(attrs={"rows": 5}),
            "contribution": forms.Textarea(attrs={"rows": 4}),
        }
        labels = {
            "full_name": "Ism va familiya",
            "role": "Lavozim",
            "role_detail": "Lavozim tafsiloti",
            "start_year": "Boshlanish yili",
            "end_year": "Tugash yili",
            "period_text": "Davr matni",
            "biography": "Biografiya",
            "contribution": "Hissa",
            "is_current": "Hozirgi rahbar",
            "order": "Tartib",
            "source_note": "Manba / tahririy izoh",
        }


class TeacherForm(ContentAdminForm):
    class Meta:
        model = TeacherProfile
        fields = [
            "full_name",
            "teacher_status",
            "subject",
            "position",
            "years_text",
            "biography",
            "contribution",
            "memorial",
            "order",
            "source_note",
        ]
        widgets = {
            "biography": forms.Textarea(attrs={"rows": 5}),
            "contribution": forms.Textarea(attrs={"rows": 4}),
        }
        labels = {
            "full_name": "Ism va familiya",
            "teacher_status": "Ustoz holati",
            "subject": "Fan",
            "position": "Lavozim",
            "years_text": "Faoliyat yillari",
            "biography": "Biografiya",
            "contribution": "Hissa",
            "memorial": "Xotira",
            "order": "Tartib",
            "source_note": "Manba / tahririy izoh",
        }


class AchievementForm(ContentAdminForm):
    class Meta:
        model = Achievement
        fields = [
            "title",
            "year",
            "date_text",
            "category",
            "level",
            "description",
            "result",
            "award",
            "participant_display",
            "participants_private",
            "is_featured",
            "order",
            "source_note",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5}),
            "participants_private": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "title": "Sarlavha",
            "year": "Yil",
            "date_text": "Sana matni",
            "category": "Toifa",
            "level": "Daraja",
            "description": "Izoh",
            "result": "Natija",
            "award": "Mukofot",
            "participant_display": "Ommaviy ishtirokchi tavsifi",
            "participants_private": "Maxfiy ishtirokchilar",
            "is_featured": "Tanlangan",
            "order": "Tartib",
            "source_note": "Manba / tahririy izoh",
        }


class NewsForm(ContentAdminForm):
    media_field = "cover"

    class Meta:
        model = NewsArticle
        fields = [
            "title",
            "category",
            "tags",
            "excerpt",
            "body",
            "author_name",
            "is_featured",
            "published_at",
            "source_note",
        ]
        widgets = {
            "excerpt": forms.Textarea(attrs={"rows": 3}),
            "body": forms.Textarea(attrs={"rows": 10}),
            "published_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
        }
        labels = {
            "title": "Sarlavha",
            "category": "Toifa",
            "tags": "Teglar",
            "excerpt": "Qisqa izoh",
            "body": "Matn",
            "author_name": "Muallif",
            "is_featured": "Tanlangan",
            "published_at": "E'lon sanasi",
            "source_note": "Manba / tahririy izoh",
        }


class AnnouncementForm(ContentAdminForm):
    media_field = "cover"

    class Meta:
        model = Announcement
        fields = [
            "title",
            "category",
            "excerpt",
            "body",
            "is_pinned",
            "expires_at",
            "link_url",
            "link_label",
            "published_at",
            "source_note",
        ]
        widgets = {
            "excerpt": forms.Textarea(attrs={"rows": 3}),
            "body": forms.Textarea(attrs={"rows": 9}),
            "expires_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "published_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
        }
        labels = {
            "title": "Sarlavha",
            "category": "Toifa",
            "excerpt": "Qisqa izoh",
            "body": "Matn",
            "is_pinned": "Muhim (yuqorida)",
            "expires_at": "Amal qilish muddati",
            "link_url": "Batafsil havola",
            "link_label": "Havola matni",
            "published_at": "E'lon sanasi",
            "source_note": "Manba / tahririy izoh",
        }


class AnnouncementCategoryForm(forms.ModelForm):
    class Meta:
        model = AnnouncementCategory
        fields = ["name", "order"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Masalan, Ota-onalar"}),
            "order": forms.NumberInput(attrs={"min": 0}),
        }
        labels = {
            "name": "Toifa nomi",
            "order": "Tartib",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "field")


class EventForm(ContentAdminForm):
    class Meta:
        model = Event
        fields = [
            "title",
            "category",
            "start_date",
            "end_date",
            "date_text",
            "time_text",
            "location",
            "excerpt",
            "description",
            "is_historical",
            "source_note",
        ]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
            "excerpt": forms.Textarea(attrs={"rows": 3}),
            "description": forms.Textarea(attrs={"rows": 6}),
        }
        labels = {
            "title": "Sarlavha",
            "category": "Toifa",
            "start_date": "Boshlanish sanasi",
            "end_date": "Tugash sanasi",
            "date_text": "Sana matni",
            "time_text": "Vaqt",
            "location": "Joy",
            "excerpt": "Qisqa izoh",
            "description": "Tavsif",
            "is_historical": "Tarixiy tadbir",
            "source_note": "Manba / tahririy izoh",
        }


class GalleryAlbumForm(ContentAdminForm):
    media_field = "cover"

    class Meta:
        model = GalleryAlbum
        fields = [
            "title",
            "category",
            "year",
            "year_text",
            "description",
            "is_featured",
            "order",
            "source_note",
        ]
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}
        labels = {
            "title": "Albom nomi",
            "category": "Toifa",
            "year": "Yil",
            "year_text": "Yil matni",
            "description": "Izoh",
            "is_featured": "Tanlangan",
            "order": "Tartib",
            "source_note": "Manba / tahririy izoh",
        }


class LibraryForm(ContentAdminForm):
    media_field = "cover"

    class Meta:
        model = ArchiveDocument
        fields = [
            "title",
            "category",
            "author",
            "editor",
            "publication_year",
            "year_text",
            "summary",
            "body",
            "file",
            "rights_status",
            "rights_note",
            "allow_download",
            "pages",
            "order",
            "source_note",
        ]
        widgets = {
            "summary": forms.Textarea(attrs={"rows": 4}),
            "body": forms.Textarea(attrs={"rows": 8}),
            "rights_note": forms.Textarea(attrs={"rows": 3}),
        }
        labels = {
            "title": "Sarlavha",
            "category": "Toifa",
            "author": "Muallif",
            "editor": "Muharrir",
            "publication_year": "Nashr yili",
            "year_text": "Yil matni",
            "summary": "Qisqa izoh",
            "body": "Matn",
            "file": "Fayl (PDF/DOCX)",
            "rights_status": "Huquq holati",
            "rights_note": "Huquq izohi",
            "allow_download": "Yuklab olishga ruxsat",
            "pages": "Sahifalar",
            "order": "Tartib",
            "source_note": "Manba / tahririy izoh",
        }


class GalleryImageForm(forms.ModelForm):
    image_upload = forms.ImageField(required=True, label="Surat")
    image_alt = forms.CharField(required=False, max_length=300, label="Alt matn")

    class Meta:
        model = GalleryImage
        fields = ["caption", "order"]
        widgets = {"caption": forms.Textarea(attrs={"rows": 2})}
        labels = {"caption": "Izoh", "order": "Tartib"}

    def __init__(self, *args, album=None, **kwargs):
        self.album = album
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "field")

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.album = self.album
        upload = self.cleaned_data["image_upload"]
        alt = self.cleaned_data.get("image_alt") or self.cleaned_data.get("caption") or "Galereya surati"
        asset = MediaAsset(
            file=upload,
            original_filename=getattr(upload, "name", "")[:255],
            alt_text=alt[:300],
            caption=self.cleaned_data.get("caption", ""),
            credit="Maktab arxivi",
            is_public=True,
            review_status=MediaAsset.ReviewStatus.APPROVED,
            publication_approval=ApprovalStatus.APPROVED,
        )
        asset.save()
        asset.compute_hash()
        asset.save(update_fields=["sha256", "width", "height"])
        obj.asset = asset
        if commit:
            obj.save()
        return obj


class UserRoleForm(forms.Form):
    ROLE_CHOICES = [
        ("user", "Foydalanuvchi"),
        ("admin", "Administrator"),
    ]
    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        label="Huquq",
        widget=forms.Select(attrs={"class": "field !min-h-8 !w-auto !py-1 !text-xs"}),
    )

    def __init__(self, *args, user=None, **kwargs):
        self.user_obj = user
        initial = kwargs.pop("initial", None)
        if initial is None and user is not None:
            initial = {"role": "admin" if user.is_staff else "user"}
        super().__init__(*args, initial=initial, **kwargs)

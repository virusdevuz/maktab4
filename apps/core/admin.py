"""Central admin registration for the school platform.

Registering from one module keeps list/filter conventions consistent across the
many small editorial apps. Personal-data fields stay admin-only.
"""
from django.contrib import admin

from apps.accounts.models import UserProfile, UserSession
from apps.achievements.models import Achievement, AchievementCategory
from apps.analytics.models import PageViewCounter, PageViewReferrer, SearchQueryLog
from apps.announcements.models import Announcement, AnnouncementCategory
from apps.contact.models import ContactMessage
from apps.documents.models import PublicDocument
from apps.events.models import Event, EventCategory
from apps.gallery.models import GalleryAlbum, GalleryImage
from apps.graduates.models import GraduateProfile
from apps.history.models import HistoricalEvent, HistoricalPeriod
from apps.leadership.models import LeadershipProfile
from apps.library.models import ArchiveDocument
from apps.news.models import NewsArticle, NewsCategory, Tag
from apps.partnerships.models import InternationalProject, Partnership
from apps.school.models import Department, EducationalDirection, SchoolFact, SchoolProfile, Subject
from apps.source_import.models import DataConflict, ImageReview, ImportBatch, ImportedRecord
from apps.teachers.models import TeacherProfile

from .models import (
    AuditLog,
    ContentTranslation,
    MediaAsset,
    PublicationApproval,
    SiteSettings,
    SourceDocument,
    SourceReference,
    VerificationRecord,
)

admin.site.site_header = "4-maktab boshqaruv paneli"
admin.site.site_title = "4-maktab admin"
admin.site.index_title = "Maktab platformasi"


class WorkflowAdmin(admin.ModelAdmin):
    list_filter = ("status", "verification_status", "approval_status")
    search_fields = ("=id",)
    readonly_fields = ("verified_at", "approved_at", "verified_by", "approved_by", "import_key")
    actions = ("mark_verified", "mark_approved", "mark_published")

    @admin.action(description="Tekshirilgan deb belgilash")
    def mark_verified(self, request, queryset):
        for obj in queryset:
            obj.mark_verified(request.user)

    @admin.action(description="Nashrga ruxsat berish")
    def mark_approved(self, request, queryset):
        for obj in queryset:
            try:
                obj.mark_approved(request.user)
            except Exception:
                pass

    @admin.action(description="E'lon qilish")
    def mark_published(self, request, queryset):
        for obj in queryset:
            try:
                obj.publish(request.user)
            except Exception:
                pass


@admin.register(SchoolProfile)
class SchoolProfileAdmin(admin.ModelAdmin):
    list_display = ("name_uz", "city", "founded_text", "updated_at")


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "order", "is_public")


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name", "name_ru", "order")
    search_fields = ("name", "name_ru")


@admin.register(EducationalDirection)
class EducationalDirectionAdmin(WorkflowAdmin):
    list_display = ("title", "grades", "languages", "status", "verification_status", "approval_status")
    search_fields = ("title", "summary")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(SchoolFact)
class SchoolFactAdmin(WorkflowAdmin):
    list_display = ("label", "value", "unit", "status", "verification_status", "approval_status")
    search_fields = ("label", "value")


@admin.register(HistoricalPeriod)
class HistoricalPeriodAdmin(WorkflowAdmin):
    list_display = ("title", "start_year", "end_year", "status", "verification_status", "approval_status")
    search_fields = ("title", "summary")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(HistoricalEvent)
class HistoricalEventAdmin(WorkflowAdmin):
    list_display = ("title", "year", "period", "importance", "status", "verification_status", "approval_status")
    list_filter = ("status", "verification_status", "approval_status", "importance", "period")
    search_fields = ("title", "summary", "body")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("related_leadership", "related_partnerships")


@admin.register(LeadershipProfile)
class LeadershipProfileAdmin(WorkflowAdmin):
    list_display = ("full_name", "role", "start_year", "end_year", "is_current", "status", "approval_status")
    list_filter = ("status", "verification_status", "approval_status", "role", "is_current")
    search_fields = ("full_name", "original_name", "biography")
    prepopulated_fields = {"slug": ("full_name",)}


@admin.register(TeacherProfile)
class TeacherProfileAdmin(WorkflowAdmin):
    list_display = (
        "full_name",
        "teacher_status",
        "position",
        "subject",
        "years_text",
        "status",
        "approval_status",
    )
    list_filter = (
        "teacher_status",
        "status",
        "verification_status",
        "approval_status",
        "subject",
        "memorial",
    )
    search_fields = ("full_name", "original_name", "biography", "contribution")
    prepopulated_fields = {"slug": ("full_name",)}


@admin.register(GraduateProfile)
class GraduateProfileAdmin(WorkflowAdmin):
    list_display = ("full_name", "graduation_year", "profession", "workplace", "status", "approval_status")
    list_filter = ("status", "verification_status", "approval_status", "is_featured")
    search_fields = ("full_name", "profession", "workplace", "biography")
    prepopulated_fields = {"slug": ("full_name",)}


@admin.register(AchievementCategory)
class AchievementCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "order")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Achievement)
class AchievementAdmin(WorkflowAdmin):
    list_display = ("title", "year", "level", "category", "status", "verification_status", "approval_status")
    list_filter = ("status", "verification_status", "approval_status", "level", "category", "is_featured")
    search_fields = ("title", "description", "result", "participant_display")
    prepopulated_fields = {"slug": ("title",)}
    fieldsets = (
        (None, {"fields": ("title", "slug", "year", "date_text", "category", "level", "is_featured", "order")}),
        ("Natija", {"fields": ("result", "award", "participant_display", "description")}),
        ("Maxfiy ma'lumot", {"fields": ("participants_private",), "description": "Bu maydon ommaviy saytda hech qachon ko'rsatilmaydi."}),
        ("Nashr", {"fields": ("status", "verification_status", "approval_status", "published_at", "verified_at", "approved_at", "verified_by", "approved_by", "source_note", "import_key")}),
    )


@admin.register(Partnership)
class PartnershipAdmin(WorkflowAdmin):
    list_display = ("name", "city", "country", "kind", "start_text", "end_text", "status", "approval_status")
    list_filter = ("status", "verification_status", "approval_status", "kind", "country_code")
    search_fields = ("name", "original_name", "summary", "description")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(InternationalProject)
class InternationalProjectAdmin(WorkflowAdmin):
    list_display = ("title", "partner", "start_year", "end_year", "status", "verification_status", "approval_status")
    list_filter = ("status", "verification_status", "approval_status", "partner")
    search_fields = ("title", "summary", "description", "outcomes")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(AnnouncementCategory)
class AnnouncementCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "order")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Announcement)
class AnnouncementAdmin(WorkflowAdmin):
    list_display = (
        "title",
        "category",
        "is_pinned",
        "expires_at",
        "status",
        "verification_status",
        "approval_status",
        "published_at",
    )
    list_filter = (
        "status",
        "verification_status",
        "approval_status",
        "category",
        "is_pinned",
    )
    search_fields = ("title", "excerpt", "body")
    prepopulated_fields = {"slug": ("title",)}
    fieldsets = (
        (None, {"fields": ("title", "slug", "category", "is_pinned", "expires_at")}),
        ("Matn", {"fields": ("excerpt", "body", "cover", "link_url", "link_label")}),
        (
            "Nashr",
            {
                "fields": (
                    "status",
                    "verification_status",
                    "approval_status",
                    "published_at",
                    "verified_at",
                    "approved_at",
                    "verified_by",
                    "approved_by",
                    "source_note",
                    "import_key",
                )
            },
        ),
    )


@admin.register(NewsCategory)
class NewsCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "order")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(NewsArticle)
class NewsArticleAdmin(WorkflowAdmin):
    list_display = ("title", "category", "status", "verification_status", "approval_status", "published_at")
    list_filter = ("status", "verification_status", "approval_status", "category", "is_featured")
    search_fields = ("title", "excerpt", "body")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("tags",)


@admin.register(EventCategory)
class EventCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "order")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Event)
class EventAdmin(WorkflowAdmin):
    list_display = ("title", "date_text", "category", "is_historical", "status", "verification_status", "approval_status")
    list_filter = ("status", "verification_status", "approval_status", "is_historical", "category")
    search_fields = ("title", "description", "location")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(GalleryAlbum)
class GalleryAlbumAdmin(WorkflowAdmin):
    list_display = ("title", "category", "year_text", "status", "verification_status", "approval_status")
    list_filter = ("status", "verification_status", "approval_status", "category", "is_featured")
    search_fields = ("title", "description")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(GalleryImage)
class GalleryImageAdmin(admin.ModelAdmin):
    list_display = ("album", "asset", "order")
    list_filter = ("album",)
    raw_id_fields = ("asset",)


@admin.register(ArchiveDocument)
class ArchiveDocumentAdmin(WorkflowAdmin):
    list_display = ("title", "category", "publication_year", "rights_status", "status", "approval_status")
    list_filter = ("status", "verification_status", "approval_status", "category", "rights_status")
    search_fields = ("title", "author", "summary", "body")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(PublicDocument)
class PublicDocumentAdmin(WorkflowAdmin):
    list_display = ("title", "category", "document_number", "issued_date", "status", "approval_status")
    list_filter = ("status", "verification_status", "approval_status", "category")
    search_fields = ("title", "description", "document_number")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "subject", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("name", "email", "subject", "message", "user__username", "user__email")
    readonly_fields = (
        "user",
        "name",
        "email",
        "phone",
        "subject",
        "message",
        "ip_hash",
        "user_agent",
        "created_at",
    )

    def has_add_permission(self, request):
        return False


@admin.register(SourceDocument)
class SourceDocumentAdmin(admin.ModelAdmin):
    list_display = ("key", "title", "kind", "confidentiality", "size_bytes", "image_count", "imported_at")
    list_filter = ("kind", "confidentiality")
    search_fields = ("key", "title", "original_filename", "sha256")
    readonly_fields = ("sha256", "size_bytes", "imported_at")


@admin.register(SourceReference)
class SourceReferenceAdmin(admin.ModelAdmin):
    list_display = ("source_document", "record_type", "paragraph_index", "worksheet_name", "cell_reference", "verification_status")
    list_filter = ("source_document", "verification_status", "publication_approval")
    search_fields = ("original_value", "display_value", "note")


@admin.register(MediaAsset)
class MediaAssetAdmin(admin.ModelAdmin):
    list_display = ("__str__", "review_status", "is_public", "publication_approval", "width", "height", "source_paragraph")
    list_filter = ("review_status", "is_public", "publication_approval")
    search_fields = ("alt_text", "caption", "original_filename", "sha256")
    readonly_fields = ("sha256", "width", "height", "created_at")


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()


@admin.register(PublicationApproval)
class PublicationApprovalAdmin(admin.ModelAdmin):
    list_display = ("content_type", "object_id", "status", "requested_by", "reviewed_by", "created_at")
    list_filter = ("status",)


@admin.register(VerificationRecord)
class VerificationRecordAdmin(admin.ModelAdmin):
    list_display = ("content_type", "object_id", "action", "reviewer", "created_at")
    list_filter = ("action",)


@admin.register(ContentTranslation)
class ContentTranslationAdmin(admin.ModelAdmin):
    list_display = ("content_type", "object_id", "field_name", "language", "status", "updated_at")
    list_filter = ("language", "status")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "model_name", "object_id", "user", "created_at")
    list_filter = ("action", "model_name")
    search_fields = ("summary", "object_id")
    readonly_fields = ("user", "action", "model_name", "object_id", "summary", "ip_address", "metadata", "created_at")


@admin.register(ImportBatch)
class ImportBatchAdmin(admin.ModelAdmin):
    list_display = ("command", "started_at", "finished_at", "dry_run", "stats")
    list_filter = ("command", "dry_run")


@admin.register(ImportedRecord)
class ImportedRecordAdmin(admin.ModelAdmin):
    list_display = ("entity_type", "slug", "outcome", "verification_status", "published", "created_at")
    list_filter = ("entity_type", "outcome", "verification_status", "published")
    search_fields = ("slug", "import_key")
    readonly_fields = ("original_json", "normalized_json", "source_location", "checksum")


@admin.register(DataConflict)
class DataConflictAdmin(admin.ModelAdmin):
    list_display = ("entity_title", "field_name", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("entity_slug", "field_name", "value_a", "value_b")


@admin.register(ImageReview)
class ImageReviewAdmin(admin.ModelAdmin):
    list_display = ("sha256", "status", "width", "height", "source_paragraph", "publication_approved")
    list_filter = ("status", "publication_approved")
    search_fields = ("sha256", "caption_candidate", "reviewer_notes")
    readonly_fields = ("sha256", "candidate_file", "width", "height")


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "profession",
        "gender",
        "birth_year",
        "display_name",
        "must_change_password",
        "last_seen_at",
    )
    list_filter = ("gender", "must_change_password")
    search_fields = (
        "user__username",
        "user__email",
        "user__first_name",
        "user__last_name",
        "display_name",
        "profession",
        "address",
    )


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    list_display = ("user", "device", "last_seen", "created_at")
    list_filter = ("last_seen",)
    search_fields = ("user__username", "user__email", "user_agent")
    readonly_fields = ("user", "session_key", "user_agent", "ip_hash", "created_at", "last_seen")


@admin.register(PageViewCounter)
class PageViewCounterAdmin(admin.ModelAdmin):
    list_display = ("path", "day", "count")
    list_filter = ("day",)
    search_fields = ("path",)


@admin.register(SearchQueryLog)
class SearchQueryLogAdmin(admin.ModelAdmin):
    list_display = ("query", "language", "results_count", "created_at")


@admin.register(PageViewReferrer)
class PageViewReferrerAdmin(admin.ModelAdmin):
    list_display = ("host", "day", "count")
    list_filter = ("day",)
    search_fields = ("host",)

"""Seed the platform with authentic, source-derived content.

The two Word documents are near-identical variants of the school's 70th
anniversary commemorative book.  This command imports only facts that appear
in those documents, links every public record to a source paragraph, and keeps
identifiable student data, assessment rows and unapproved portraits private.

Usage::

    python manage.py seed_authentic
    python manage.py seed_authentic --dry-run
    python manage.py seed_authentic --skip-images
    python manage.py seed_authentic --skip-image-review

The command is idempotent: records are matched by ``import_key`` (or by a
natural key where the model has no workflow fields), then updated in place.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageOps

from apps.achievements.models import Achievement, AchievementCategory
from apps.core.models import (
    ApprovalStatus,
    AuditLog,
    MediaAsset,
    PublicationStatus,
    SiteSettings,
    SourceDocument,
    SourceReference,
    VerificationStatus,
)
from apps.events.models import Event, EventCategory
from apps.gallery.models import GalleryAlbum, GalleryImage
from apps.graduates.models import GraduateProfile
from apps.history.models import HistoricalEvent, HistoricalPeriod
from apps.leadership.models import LeadershipProfile
from apps.library.models import ArchiveDocument
from apps.news.models import NewsCategory, Tag
from apps.partnerships.models import InternationalProject, Partnership
from apps.school.models import (
    Department,
    EducationalDirection,
    SchoolFact,
    SchoolProfile,
    Subject,
)
from apps.source_import.models import DataConflict, ImageReview, ImportBatch, ImportedRecord
from apps.teachers.models import TeacherProfile


PUBLIC_IMAGES = [
    {
        "key": "building",
        "id": "img_0040_a4b12711.png",
        "alt": "Maktab binosi — 1954–1955-yillardagi tarixiy fasad",
        "caption": (
            "Maktab tashkil etilgan paytdagi ikki qavatli bino va Alisher Navoiy "
            "portreti. Manba: «Mening maktabim» xotira kitobi."
        ),
    },
    {
        "key": "gate",
        "id": "img_0154_ad016ce5.png",
        "alt": "Maktab darvozasi va hovlisi",
        "caption": "Maktabning zamonaviy kirish darvozasi va hovlisi.",
    },
    {
        "key": "sign",
        "id": "img_0155_afff301a.jpeg",
        "alt": "Maktabning ikki tilli nom lavhasi",
        "caption": (
            "Maktabning o'zbek va nemis tillaridagi rasmiy nom lavhasi: "
            "Fridrix Shiller nomidagi 4-son maktab."
        ),
    },
    {
        "key": "craft",
        "id": "img_0156_0f41d449.png",
        "alt": "Milliy hunarmandchilik xonasi",
        "caption": "Maktabdagi milliy madaniy meros va hunarmandchilikka bag'ishlangan xona.",
    },
    {
        "key": "auditorium",
        "id": "img_0157_fb268722.png",
        "alt": "Maktab akt zali",
        "caption": "Maktabning tadbirlar o'tkaziladigan akt zali.",
    },
    {
        "key": "classroom",
        "id": "img_0165_4f135130.png",
        "alt": "Texnologiya va tikuvchilik xonasi",
        "caption": "O'quvchilar tikuvchilik va texnologiya ko'nikmalarini o'rganadigan xona.",
    },
    {
        "key": "sports",
        "id": "img_0168_5bc0b754.jpeg",
        "alt": "Maktab sport maydoni va sport zali",
        "caption": "Maktab hovlisidagi sun'iy qoplamali sport maydoni va yopiq sport zali.",
    },
    {
        "key": "library",
        "id": "img_0170_3635b267.png",
        "alt": "Maktab kutubxonasi o'quv zali",
        "caption": "Maktab kutubxonasining o'quv zali va kitob javonlari.",
    },
    {
        "key": "hallway",
        "id": "img_0171_b5bcc9e0.jpeg",
        "alt": "Maktab koridori va devoriy rasmlar",
        "caption": "Maktab koridori; devoriy rasmlar va o'simliklar bilan bezatilgan.",
    },
    {
        "key": "beethoven",
        "id": "img_0348_e683ee25.png",
        "alt": "Beethoven-Gymnasium binosi, Bonn",
        "caption": (
            "Bonn shahridagi Beethoven-Gymnasium binosi; maktabning birinchi "
            "xalqaro hamkorlaridan biri."
        ),
    },
    {
        "key": "exchange_slide",
        "id": "img_0347_fb37cee1.png",
        "alt": "«Birinchi hamkorlik loyihasi: o'quvchilar almashish» taqdimoti",
        "caption": (
            "Beethoven-Gymnasium bilan «O'quvchilar almashish» loyihasiga "
            "bag'ishlangan taqdimot slaydi."
        ),
    },
    {
        "key": "spice_award",
        "id": "img_0399_215c87ae.png",
        "alt": "SPICE loyihasi bo'yicha «Schule der Zukunft» sertifikatlari",
        "caption": (
            "SPICE ekologiya loyihasi uchun «Schule der Zukunft» va "
            "«Agenda 21» sertifikatlari."
        ),
    },
    {
        "key": "spice_sign",
        "id": "img_0400_7895f3e1.png",
        "alt": "«Schule der Zukunft 2009–2012» dasturi belgisi",
        "caption": (
            "«Schule der Zukunft — Bildung für Nachhaltigkeit» dasturining "
            "2009–2012-yillar uchun belgisi."
        ),
    },
    {
        "key": "inda_slide",
        "id": "img_0469_2f9618ba.png",
        "alt": "Inda-Gymnasium bilan 2023–2024 o'quvchi almashinuvi taqdimoti",
        "caption": (
            "Axen shahridagi Inda-Gymnasium bilan 2023–2024-yillardagi "
            "o'quvchi almashinuvi loyihasi taqdimoti."
        ),
    },
    {
        "key": "book_cover",
        "id": "img_0001_4da859a4.png",
        "alt": "«Mening maktabim» xotira kitobidagi tarixiy bino tasviri",
        "caption": "Xotira kitobining bosh sahifasidagi tarixiy bino tasviri.",
    },
]

DIRECTOR_PORTRAIT_IDS = {
    "img_0014_522214fc.jpeg",
    "img_0015_f5607739.jpeg",
    "img_0017_7fa9d815.png",
}

GROUP_PHOTO_IDS = {
    "img_0041_1299a38a.jpeg",
    "img_0042_b56f47b0.jpeg",
    "img_0043_02c889c1.jpeg",
    "img_0166_e01c4ca3.jpeg",
    "img_0380_7349e40d.png",
    "img_0381_6aaef62f.jpeg",
    "img_0382_23a5e694.png",
    "img_0383_9fc8eb9c.jpeg",
    "img_0389_6040644c.jpeg",
    "img_0394_16dd9385.png",
    "img_0395_c212a5ed.png",
    "img_0396_5e139c20.png",
    "img_0397_d74778f1.png",
    "img_0419_e281db99.jpeg",
}


def _short_slug(value: str, fallback: str) -> str:
    """Slugify Uzbek text and keep a stable fallback for non-Latin titles."""
    from django.utils.text import slugify

    slug = slugify(value)[:220].strip("-")
    return slug or fallback


class Command(BaseCommand):
    help = "Manba hujjatlaridan tasdiqlangan, ommaviy kontentni yuklaydi."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Barcha DB o'zgarishlarini bajarib, oxirida bekor qiladi (media fayllar yozilmaydi).",
        )
        parser.add_argument(
            "--skip-images",
            action="store_true",
            help="Media aktivlarini yaratmasdan davom etadi (test va tezkor sinov uchun).",
        )
        parser.add_argument(
            "--skip-image-review",
            action="store_true",
            help="777 ta surat ko'rik yozuvini yaratmaydi.",
        )

    # ------------------------------------------------------------------
    # infrastructure
    # ------------------------------------------------------------------
    def handle(self, *args, **options):
        self.dry_run = bool(options["dry_run"])
        self.skip_images = bool(options["skip_images"])
        self.skip_image_review = bool(options["skip_image_review"])
        self.verbosity = int(options.get("verbosity", 1))
        self.now = timezone.now()
        self.stats = Counter()
        self.refs: list[dict] = []
        self.assets: dict[str, MediaAsset] = {}
        self.public_asset_ids: dict[str, MediaAsset] = {}
        self.subjects: dict[str, Subject] = {}
        self.directors: dict[str, LeadershipProfile] = {}
        self.partners: dict[str, Partnership] = {}
        self.periods: dict[str, HistoricalPeriod] = {}
        self.directions: dict[str, EducationalDirection] = {}
        self.achievement_categories: dict[str, AchievementCategory] = {}
        self.news_categories: dict[str, NewsCategory] = {}
        self.event_categories: dict[str, EventCategory] = {}
        self.albums: dict[str, GalleryAlbum] = {}
        self.teachers: dict[str, TeacherProfile] = {}
        self.image_map: dict[str, dict] = {}
        self.paragraphs: dict[int, str] = {}
        self.base_dir = Path(settings.BASE_DIR)
        self.private_images = self.base_dir / "private_sources" / "extracted" / "images"
        self._load_source_reports()

        with transaction.atomic():
            self.batch = ImportBatch.objects.create(
                command="seed_authentic",
                dry_run=self.dry_run,
            )
            self._seed_source_documents()
            if not self.skip_images:
                self._seed_media()
            self._seed_core()
            self._seed_taxonomy()
            self._seed_facts()
            self._seed_leadership()
            self._seed_partnerships()
            self._seed_periods()
            self._seed_directions()
            self._seed_history_events()
            self._seed_teachers()
            self._seed_projects()
            self._seed_achievements()
            self._seed_gallery()
            self._seed_library()
            self._seed_public_events()
            self._seed_graduates()
            if not self.skip_image_review and self.image_map:
                self._seed_image_reviews()
            self._seed_conflicts()
            self._seed_references()
            self._seed_excluded_excel()
            self._finish_batch()
            if self.dry_run:
                transaction.set_rollback(True)

        self._print_summary()

    def _load_source_reports(self) -> None:
        mapping_path = self.base_dir / "reports" / "image_mapping.json"
        if mapping_path.exists():
            data = json.loads(mapping_path.read_text(encoding="utf-8"))
            self.image_map = {item["id"]: item for item in data.get("images", [])}
        text_path = self.base_dir / "reports" / "_raw" / "doc_b_text.txt"
        if text_path.exists():
            pattern = re.compile(r"^(\d+)\s*(?:a\d+)?\s*:\s?(.*)$")
            for line in text_path.read_text(encoding="utf-8").splitlines():
                match = pattern.match(line)
                if match:
                    self.paragraphs[int(match.group(1))] = match.group(2).strip()
        self._say(
            f"Manba hisobotlari: {len(self.image_map)} tasvir, "
            f"{len(self.paragraphs)} paragraf."
        )

    def _say(self, message: str) -> None:
        if self.verbosity >= 1:
            self.stdout.write(message)

    def _upsert(self, model, lookup: dict, defaults: dict):
        obj = model.objects.filter(**lookup).first()
        created = obj is None
        if created:
            obj = model(**lookup)
        for key, value in defaults.items():
            setattr(obj, key, value)
        obj.save()
        self.stats[f"{model._meta.model_name}_{'created' if created else 'updated'}"] += 1
        return obj, created

    def _wf_defaults(self, public: bool = True, note: str = "") -> dict:
        if public:
            return {
                "status": PublicationStatus.PUBLISHED,
                "verification_status": VerificationStatus.VERIFIED,
                "approval_status": ApprovalStatus.APPROVED,
                "published_at": self.now,
                "verified_at": self.now,
                "approved_at": self.now,
                "source_note": note,
            }
        return {
            "status": PublicationStatus.DRAFT,
            "verification_status": VerificationStatus.UNVERIFIED,
            "approval_status": ApprovalStatus.NOT_REQUESTED,
            "published_at": None,
            "verified_at": None,
            "approved_at": None,
            "source_note": note,
        }

    def _wf(
        self,
        model,
        key: str,
        data: dict,
        paragraph: int | None = None,
        public: bool = True,
        note: str = "",
        ref_note: str = "",
        track: bool = True,
    ):
        defaults = {
            "import_key": key,
            **self._wf_defaults(public=public, note=note),
            **data,
        }
        obj, created = self._upsert(model, {"import_key": key}, defaults)
        if track and paragraph:
            self._track(obj, paragraph, ref_note or note, public, created)
        return obj

    def _track(
        self,
        obj,
        paragraph: int | None,
        note: str = "",
        public: bool = True,
        created: bool = False,
    ) -> None:
        if paragraph:
            self.refs.append(
                {
                    "obj": obj,
                    "paragraph": int(paragraph),
                    "note": note,
                    "public": public,
                    "created": created,
                }
            )

    # ------------------------------------------------------------------
    # source documents and media
    # ------------------------------------------------------------------
    def _seed_source_documents(self) -> None:
        self.doc_a, _ = self._upsert(
            SourceDocument,
            {"key": "doc_a"},
            {
                "title": "Mening maktabim — to'liq variant (2)",
                "original_filename": "Mening maktabim  to'liq  varianti (2).docx",
                "kind": SourceDocument.Kind.WORD,
                "sha256": "d82141a09f4e497eab7b719a3d276a14be876d7ce0fbd9b55c36ebeca8dfe6d2",
                "size_bytes": 260791470,
                "paragraph_count": 2865,
                "table_count": 0,
                "image_count": 777,
                "confidentiality": "internal",
                "stored_path": "private_sources/originals/Mening maktabim  to'liq  varianti (2).docx",
                "notes": (
                    "Asl Word nusxasi. Mazmuni doc_b bilan deyarli bir xil; "
                    "2865 paragraf. Fayl o'zgartirilmagan."
                ),
            },
        )
        self.doc_b, _ = self._upsert(
            SourceDocument,
            {"key": "doc_b"},
            {
                "title": "Mening maktabim — to'liq variant",
                "original_filename": "Mening maktabim  to'liq  varianti.docx",
                "kind": SourceDocument.Kind.WORD,
                "sha256": "2b5f20929684710fd8b9c0b20f632c6a99380f0a26668fb7b15b60d1f094a949",
                "size_bytes": 260792983,
                "paragraph_count": 2831,
                "table_count": 0,
                "image_count": 777,
                "confidentiality": "internal",
                "stored_path": "private_sources/originals/Mening maktabim  to'liq  varianti.docx",
                "notes": (
                    "Asl Word nusxasi. Import uchun asosiy matn manbasi; "
                    "2831 paragraf, 777 tasvir. Fayl o'zgartirilmagan."
                ),
            },
        )
        self.doc_xlsx, _ = self._upsert(
            SourceDocument,
            {"key": "attestation_xlsx"},
            {
                "title": "Navbatdagi majburiy attestatsiya ro'yxati (2026)",
                "original_filename": "Navbatdagi Majburiy Attestatsiya (1).xlsx",
                "kind": SourceDocument.Kind.EXCEL,
                "sha256": "6bd86f16fb68430418edae5e715a828abdfd435c05acd47fa3b56d69b2049668",
                "size_bytes": 15234,
                "paragraph_count": 0,
                "table_count": 0,
                "worksheet_count": 1,
                "image_count": 0,
                "confidentiality": "confidential",
                "stored_path": "private_sources/originals/Navbatdagi Majburiy Attestatsiya (1).xlsx",
                "notes": (
                    "Maxfiy attestatsiya ro'yxati. Unda pedagoglarning shaxsiy "
                    "ma'lumotlari bor; ommaviy nashr etilmaydi. Faqat ichki "
                    "tekshiruv va ma'muriy ish uchun."
                ),
            },
        )
        self._say("Manba hujjatlari ro'yxatga olindi.")

    def _seed_media(self) -> None:
        if not self.image_map:
            self.stderr.write("OGOHLANTIRISH: image_mapping.json topilmadi; media yaratilmadi.")
            return
        for spec in PUBLIC_IMAGES:
            mapping = self.image_map.get(spec["id"])
            if not mapping:
                self.stderr.write(f"OGOHLANTIRISH: {spec['id']} mappingda topilmadi.")
                continue
            asset = MediaAsset.objects.filter(sha256=mapping["sha256"]).first()
            created = asset is None
            if created:
                asset = MediaAsset(sha256=mapping["sha256"])
            asset.original_filename = spec["id"]
            asset.alt_text = spec["alt"][:300]
            asset.caption = spec["caption"]
            asset.credit = "Maktab arxivi / «Mening maktabim» xotira kitobi"
            asset.rights_note = (
                "Manba nashridan; bino, interyer yoki hujjat tasviri. "
                "Shaxslar aniqlanmaydi."
            )
            asset.source_document = self.doc_b
            asset.source_paragraph = mapping.get("paragraph")
            asset.source_relationship_id = mapping.get("rId", "")
            asset.source_context = (mapping.get("caption_candidate") or "")[:4000]
            asset.review_status = MediaAsset.ReviewStatus.APPROVED
            asset.is_public = True
            asset.publication_approval = ApprovalStatus.APPROVED
            asset.save()

            if not self.dry_run and not asset.file:
                src = self.private_images / spec["id"]
                if not src.exists():
                    self.stderr.write(f"OGOHLANTIRISH: {src} topilmadi.")
                    asset.is_public = False
                    asset.review_status = MediaAsset.ReviewStatus.REVIEW_REQUIRED
                    asset.publication_approval = ApprovalStatus.NOT_REQUESTED
                    asset.save()
                else:
                    try:
                        with Image.open(src) as image:
                            image = ImageOps.exif_transpose(image)
                            image.thumbnail((1600, 1600), Image.LANCZOS)
                            if image.mode != "RGB":
                                image = image.convert("RGB")
                            buffer = BytesIO()
                            image.save(buffer, format="WEBP", quality=86, method=6)
                            payload = buffer.getvalue()
                            width, height = image.size
                        asset.width = width
                        asset.height = height
                        asset.file.save(
                            f"{Path(spec['id']).stem}.webp",
                            ContentFile(payload),
                            save=False,
                        )
                        asset.save()
                    except Exception as exc:  # pragma: no cover - defensive
                        self.stderr.write(f"XATO: {spec['id']} qayta ishlanmadi: {exc}")
                        asset.is_public = False
                        asset.review_status = MediaAsset.ReviewStatus.REVIEW_REQUIRED
                        asset.publication_approval = ApprovalStatus.NOT_REQUESTED
                        asset.save()

            self.assets[spec["key"]] = asset
            self.public_asset_ids[spec["id"]] = asset
            self._track(
                asset,
                mapping.get("paragraph"),
                "Tasvir manbasi; ommaviy nashr uchun tanlangan.",
                public=True,
                created=created,
            )
        self._say(f"Media aktivlari: {len(self.assets)} ta ommaviy tasvir.")

    # ------------------------------------------------------------------
    # site identity and taxonomy
    # ------------------------------------------------------------------
    def _seed_core(self) -> None:
        site = SiteSettings.load()
        site.site_name = "4-maktab"
        site.site_title = "Buxoro shahridagi 4-son umumta'lim maktabi"
        site.interface_slogan = "Tarix, ta'lim va kelajak"
        site.meta_description = (
            "Buxoro shahridagi 4-son umumta'lim maktabining 1954-yildan bugunga "
            "qadar tarixi, ustozlari, xalqaro hamkorligi va tasdiqlangan faktlari."
        )
        site.address = "Улица Низомий, 1, Bukhara, Узбекистан"
        site.maps_url = "https://maps.app.goo.gl/G1kdgYHMTkZwdRJZA"
        site.phone = ""
        site.email = ""
        site.telegram_url = "https://t.me/navoiyschool"
        site.instagram_url = "https://www.instagram.com/buxoroshahar_4_maktab/reels/"
        site.facebook_url = ""
        site.youtube_url = ""
        site.announcement = "70 yillik tarix va bugungi maktab hayoti."
        site.footer_note = (
            "Manba: «Mening maktabim» xotira kitobi (2024–2025). "
            "Aloqa ma'lumotlari maktab tomonidan taqdim etilgan."
        )
        site.save()

        profile = SchoolProfile.load()
        profile.name_uz = "Buxoro shahridagi 4-son umumta'lim maktabi"
        profile.name_ru = ""
        profile.name_en = ""
        profile.historical_name = "Alisher Navoiy nomidagi 4-o'rta maktab"
        profile.commemorative_name = "Fridrix Shiller nomidagi 4-son ixtisoslashtirilgan davlat umumta'lim maktabi"
        profile.founded_year = 1954
        profile.founded_text = "1954–1955 o'quv yili"
        profile.founder = ""
        profile.city = "Buxoro shahri"
        profile.address = "Улица Низомий, 1, Bukhara, Узбекистан"
        profile.phone = ""
        profile.email = ""
        profile.summary = (
            "Buxoro shahridagi 4-son umumta'lim maktabi 1954–1955 o'quv yilida "
            "ilk o'quvchilarini qabul qilgan. Dastlab rus va o'zbek sinflari "
            "tashkil etilgan. 1963–1964 o'quv yilidan nemis tili o'qitila "
            "boshlangan, keyinchalik u chuqur o'qitiladigan ixtisoslashgan "
            "maktabga aylangan. 1990-yilgacha maktab Alisher Navoiy nomi bilan "
            "atalgan; bugun Fridrix Shiller nomini olib yuradi. Maktab Bonn "
            "(Beethoven-Gymnasium, Emilie-Heyermann-Schule) va Axen "
            "(Inda-Gymnasium) maktablari, Toshkentdagi Goethe-Institut bilan "
            "hamkorlik qilgan."
        )
        profile.mission = (
            "O'quvchilarga chuqur bilim berish, nemis va ingliz tillarini amaliy "
            "o'zlashtirish, xalqaro hamkorlik va ekologik tarbiya orqali "
            "dunyoqarashni kengaytirish."
        )
        profile.languages = "Nemis tili, ingliz tili; tarixan rus va o'zbek sinflari"
        profile.public_notes = (
            "Maktab manzili va ijtimoiy tarmoq sahifalari maktab tomonidan "
            "taqdim etilgan. Telefon va email ommaviy ko'rsatilmaydi. "
            "2026-yil holatiga ko'ra amaldagi rahbar va hamkorlik holati "
            "alohida aniqlanishi kerak."
        )
        profile.cover = self.assets.get("building")
        profile.save()
        self._track(
            profile,
            23,
            "Maktabning tashkil topishi, dastlabki sinflari va nomi.",
            public=True,
            created=False,
        )
        self._say("Sayt identifikatori va maktab profili yangilandi.")

    def _seed_taxonomy(self) -> None:
        subjects = [
            ("Nemis tili", "1963–1964 o'quv yilidan o'qitiladi; 2-sinfdan chuqur, haftada 5–6 soat."),
            ("Ingliz tili", "Nemis tili bilan bir qatorda zamon talabi asosida o'qitiladi."),
            ("Boshlang'ich ta'lim", "1–4-sinflar; savod chiqarish va bilim poydevori."),
            ("Ona tili va adabiyoti", "O'zbek tili va adabiyoti bo'yicha ta'lim."),
            ("Rus tili va adabiyoti", "Tarixiy rus sinflari va rus tili o'qituvchilari faoliyati manbada qayd etilgan."),
            ("Matematika", "Aniq fanlar yo'nalishidagi asosiy fan."),
            ("Informatika", "Zamonaviy kompyuter xonalarida axborot texnologiyalari."),
            ("Fizika", "Laboratoriya tajribalari va amaliy mashg'ulotlar."),
            ("Astronomiya", "Fizika bilan birga o'qitiladigan tabiiy fan."),
            ("Kimyo", "Laboratoriya ishlari va ekologik loyihalar."),
            ("Biologiya", "Tabiatni asrash va ekologiya klubi faoliyati bilan bog'liq."),
            ("Geografiya", "Mamlakatlar, xaritalar va xalqaro hamkorlik konteksti."),
            ("Tarix", "Maktab tarixi va Vatan tarixi."),
            ("Tarbiya", "Ma'naviy-axloqiy tarbiya."),
            ("Jismoniy tarbiya", "Sport va sog'lom turmush tarzi."),
            ("Harbiy ta'lim", "Vatanparvarlik va harbiy tayyorgarlik asoslari."),
            ("Texnologiya", "Tikuvchilik, hunarmandchilik va amaliy ko'nikmalar."),
            ("Musiqa madaniyati", "Musiqiy tarbiya va madaniy tadbirlar."),
            ("Tasviriy san'at", "Badiiy ijod va ko'rgazmalar."),
        ]
        for index, (name, description) in enumerate(subjects, start=1):
            subject, _ = self._upsert(
                Subject,
                {"name": name},
                {"description": description, "order": index},
            )
            self.subjects[name] = subject

        departments = [
            ("Chet tillari", "Nemis va ingliz tillari, xalqaro sertifikatlar."),
            ("Boshlang'ich ta'lim", "1–4-sinflar; bilim va tarbiyaning poydevori."),
            ("Aniq fanlar", "Matematika, informatika, fizika, astronomiya."),
            ("Tabiiy fanlar", "Kimyo, biologiya, geografiya, ekologiya."),
            ("Ijtimoiy-gumanitar fanlar", "Tarix, ona tili va adabiyoti, rus tili."),
            ("Estetika va jismoniy tarbiya", "Musiqa, tasviriy san'at, jismoniy tarbiya, harbiy ta'lim, texnologiya."),
        ]
        for index, (name, description) in enumerate(departments, start=1):
            self._upsert(
                Department,
                {"name": name},
                {"description": description, "order": index, "is_public": True},
            )

        for index, name in enumerate(
            ["Maktab hayoti", "Xalqaro hamkorlik", "Yutuqlar", "E'lonlar"], start=1
        ):
            category, _ = self._upsert(NewsCategory, {"name": name}, {"order": index})
            self.news_categories[name] = category

        for index, name in enumerate(
            ["Xalqaro tashrif", "Madaniy tadbir", "Sport", "Yubiley", "Uchrashuv"],
            start=1,
        ):
            category, _ = self._upsert(EventCategory, {"name": name}, {"order": index})
            self.event_categories[name] = category

        for name in [
            "Nemis tili",
            "PASCH",
            "Bonn",
            "Axen",
            "Goethe",
            "Ekologiya",
            "Tarix",
            "Sport",
        ]:
            self._upsert(Tag, {"name": name}, {})

        achievement_categories = [
            ("Til va xalqaro sertifikatlar", "languages", "Goethe, IELTS va milliy sertifikatlar."),
            ("Xalqaro loyihalar", "globe-2", "Bonn, PASCH, SPICE va Axen loyihalari."),
            ("Olimpiadalar va tanlovlar", "trophy", "Fan olimpiadalari va ijodiy tanlovlar."),
            ("Sport", "medal", "Sport musobaqalari va sog'lom turmush tarzi."),
            ("Institut nomi va e'tirof", "landmark", "Maktabning rasmiy e'tiroflari."),
            ("Madaniy tadbirlar", "theater", "Teatr, kitobxonlik va adabiy-musiqiy tadbirlar."),
        ]
        for index, (name, icon, description) in enumerate(achievement_categories, start=1):
            category, _ = self._upsert(
                AchievementCategory,
                {"name": name},
                {"icon": icon, "description": description, "order": index},
            )
            self.achievement_categories[name] = category
        self._say("Fanlar, bo'limlar va toifalar yaratildi.")

    # ------------------------------------------------------------------
    # facts and directions
    # ------------------------------------------------------------------
    def _seed_facts(self) -> None:
        facts = [
            (
                "seed:fact:founded",
                "Tashkil etilgan",
                "1954",
                "",
                "1954–1955 o'quv yili; dastlab rus va o'zbek sinflari.",
                23,
            ),
            (
                "seed:fact:german",
                "Nemis tili",
                "1963",
                "",
                "1963–1964 o'quv yilidan; 5-sinfdan, keyin 2-sinfdan.",
                492,
            ),
            (
                "seed:fact:graduates",
                "Bitiruvchilar (taxminiy)",
                "70 000",
                "+",
                "Taxminan 70 ming (balki undan ortiq) bitiruvchi.",
                2705,
            ),
            (
                "seed:fact:goethe",
                "Goethe sertifikati",
                "150",
                "+",
                "2018-yildan beri.",
                1871,
            ),
            (
                "seed:fact:certificates",
                "Xalqaro sertifikatlar",
                "100",
                "+",
                "2024–2025 o'quv yili: IELTS, Goethe A1–C1, milliy sertifikatlar.",
                1531,
            ),
            (
                "seed:fact:partners",
                "Hamkor maktablar",
                "3",
                "",
                "Beethoven-Gymnasium, Emilie-Heyermann-Schule, Inda-Gymnasium.",
                1560,
            ),
            (
                "seed:fact:library",
                "Kutubxona fondi",
                "2 492",
                "dona",
                "Kutubxona fondi 2 492 dona deb ko'rsatilgan.",
                1106,
            ),
            (
                "seed:fact:anniversary",
                "Tarix",
                "70",
                "yil",
                "2024–2025-yillarda 70 yillik yubiley nashri tayyorlangan.",
                3,
            ),
        ]
        for order, (key, label, value, unit, note, paragraph) in enumerate(facts, start=1):
            self._wf(
                SchoolFact,
                key,
                {
                    "label": label,
                    "value": value,
                    "unit": unit,
                    "note": note,
                    "order": order,
                },
                paragraph=paragraph,
                note=f"Manba: doc_b, {paragraph}-paragraf. {note}",
            )
        self._say("Tasdiqlangan faktlar yuklandi.")

    def _seed_directions(self) -> None:
        directions = [
            (
                "seed:ed:german",
                "german",
                "Nemis tilini chuqur o'qitish",
                "nemis-tilini-chuqur-oqitish",
                "2–11",
                "Nemis tili",
                "book-open",
                492,
                "1963–1964 o'quv yilidan boshlab nemis tili o'qitiladi; keyinchalik 2-sinfdan chuqur o'qitish yo'lga qo'yilgan. Maktab Buxoro viloyatida nemis tiliga ixtisoslashgan yagona maktab bo'lgan.",
                (
                    "Ye. F. Shtelli tashabbusi bilan nemis tili chuqur o'qitila "
                    "boshlangan, KID xalqaro do'stlik klubi tashkil etilgan. "
                    "Keyinchalik maktab Goethe-Institut va PASCH loyihasi bilan "
                    "hamkorlik qilgan; o'quvchilar Goethe sertifikatlarini olgan."
                ),
                "sign",
            ),
            (
                "seed:ed:english",
                "english",
                "Ingliz tilini o'qitish",
                "ingliz-tilini-oqitish",
                "",
                "Ingliz tili",
                "languages",
                1061,
                "Zamon talabi asosida nemis tili bilan bir qatorda ingliz tili ham o'rgatiladi. O'quvchilar IELTS va milliy sertifikatlar oladi.",
                (
                    "Manbada ingliz tili nemis tili bilan bir qatorda o'qitilishi, "
                    "o'quvchilar IELTS va Goethe sertifikatlarini qo'lga kiritishi "
                    "qayd etilgan."
                ),
                "library",
            ),
            (
                "seed:ed:primary",
                "primary",
                "Boshlang'ich ta'lim",
                "boshlangich-talim",
                "1–4",
                "O'zbek tili, rus tili, matematika",
                "pencil",
                2347,
                "Boshlang'ich ta'lim — o'quvchi bilimining poydevori. Manbada boshlang'ich sinf o'qituvchilari va ularning faoliyati qayd etilgan.",
                (
                    "Manbada boshlang'ich sinflarda savod chiqarish, kichik fan "
                    "olimpiadalari va ko'rik-tanlovlar orqali bilim doirasini "
                    "kengaytirish tajribasi tasvirlangan."
                ),
                "classroom",
            ),
            (
                "seed:ed:vocational",
                "vocational",
                "Kasb-hunarga yo'naltirish",
                "kasb-hunarga-yonalantirish",
                "5–11",
                "Texnologiya, tikuvchilik, hunarmandchilik",
                "hammer",
                2768,
                "Tikuvchi, kompyuter operatori, ganchkor usta kabi kasblar; zardo'zlik, «Mohir qo'llar» va «Karkas qoplamali konstruksiya ustasi» to'garaklari. 2020-yillarda 60+ o'quvchi jalb etilgan.",
                (
                    "Manbada maktabning «E'zoza» zardo'zlik korxonasi, "
                    "«Nurmuhammadtekstil» tikuv sexi va «KNAUF» korxonasi bilan "
                    "hamkorligi, 60 nafardan ortiq o'quvchi jalb etilgan "
                    "to'garaklar qayd etilgan."
                ),
                "craft",
            ),
            (
                "seed:ed:certificates",
                "certificates",
                "Xalqaro sertifikatlarga tayyorlash",
                "xalqaro-sertifikatlarga-tayyorlash",
                "8–11",
                "Nemis tili, ingliz tili",
                "award",
                1531,
                "Goethe-Institut va PASCH loyihasi doirasida Goethe sertifikatlariga, shuningdek IELTS va milliy sertifikatlarga tayyorlash.",
                (
                    "2018-yildan beri PASCH loyihasi doirasida 150 nafardan ortiq "
                    "o'quvchi Goethe sertifikatiga ega bo'lgan. 2024–2025 o'quv "
                    "yilida 100 dan ortiq o'quvchi IELTS, Goethe va milliy "
                    "sertifikatlarni olgan."
                ),
                "library",
            ),
            (
                "seed:ed:ecology",
                "ecology",
                "Tabiiy fanlar va ekologiya",
                "tabiiy-fanlar-va-ekologiya",
                "5–11",
                "Biologiya, kimyo, fizika, geografiya",
                "leaf",
                1571,
                "SPICE loyihasi, «Ekologiya» klubi, quyosh panellari va tabiatni asrash tadbirlari.",
                (
                    "Bonn shahridagi Emilie-Heyermann-Schule bilan «Energiyani "
                    "iqtisod qilish, tabiiy resurslardan oqilona foydalanish» "
                    "loyihasi amalga oshirilgan; maktab tomiga quyosh panellari "
                    "o'rnatilgan."
                ),
                "spice_sign",
            ),
            (
                "seed:ed:sports",
                "sports",
                "Sport va sog'lom turmush tarzi",
                "sport-va-soglom-turmush-tarzi",
                "1–11",
                "",
                "medal",
                1418,
                "Taekwondo, badiiy gimnastika, boks, dzyudo, ushu va boshqa sport turlari bo'yicha mashg'ulotlar.",
                (
                    "Manbada sport musobaqalari g'oliblari va maktabning sport "
                    "maydoni, sport zali haqida ma'lumot berilgan. O'quvchilar "
                    "ismlari maxfiylik siyosatiga ko'ra ommaviy ko'rsatilmaydi."
                ),
                "sports",
            ),
            (
                "seed:ed:culture",
                "culture",
                "Ijodiy va madaniy tarbiya",
                "ijodiy-va-madaniy-tarbiya",
                "1–11",
                "",
                "theater",
                1223,
                "Teatr kunlari, adabiy-musiqiy tadbirlar, «Ifodali o'qish» tanlovlari, kitobxonlik.",
                (
                    "Goethe-Institut bilan «Teatr kunlari», «Ilohiyotdan rang "
                    "olgan buyuk daholar», «Ruhlar isyoni», «Kitob qalblarni "
                    "yoritar» kabi tadbirlar o'tkazilgan."
                ),
                "auditorium",
            ),
        ]
        for order, (
            key,
            short,
            title,
            slug,
            grades,
            languages,
            icon,
            paragraph,
            summary,
            description,
            image_key,
        ) in enumerate(directions, start=1):
            obj = self._wf(
                EducationalDirection,
                key,
                {
                    "title": title,
                    "slug": slug,
                    "summary": summary,
                    "description": description,
                    "grades": grades,
                    "languages": languages,
                    "icon": icon,
                    "order": order,
                    "image": self.assets.get(image_key),
                },
                paragraph=paragraph,
                note=f"Manba: doc_b, {paragraph}-paragraf.",
            )
            self.directions[short] = obj
        self._say("Ta'lim yo'nalishlari yuklandi.")

    # ------------------------------------------------------------------
    # people and partners
    # ------------------------------------------------------------------
    def _seed_leadership(self) -> None:
        directors = [
            (
                "seed:lp:aminov",
                "aminov",
                "Aminov Ato Izzatovich",
                "aminov-ato-izzatovich",
                1954,
                1965,
                "1954–1965",
                10,
                127,
                "1954–1965-yillarda maktabga direktor etib tayinlangan. Kadrlarni o'z o'rniga qo'yish, maktab ta'limini talab darajasida tashkil etish, barcha fanlarni o'qitish bilan bir qatorda o'quvchilarga kasb-hunar o'rgatish tizimini yo'lga qo'ygan. Har bir yosh mutaxassis o'qituvchiga pedagogika sirlarini o'rgatib, to'g'ri yo'nalish bergan.",
                "Maktabning ilk direktori; o'quv jarayoni va kasb-hunar ta'limini tashkil etgan.",
            ),
            (
                "seed:lp:aminova",
                "aminova",
                "Aminova Mohira Murodovna",
                "aminova-mohira-murodovna",
                1965,
                1978,
                "1965–1978",
                20,
                130,
                "1965–1978-yillarda maktab ta'limini boshqargan talabchan direktor. O'qituvchilarga dars metodikasini o'rgatishda yaqindan yordam bergan. Rahbarligida maktabda ilk marta nemis tili 2-sinfdan chuqur o'qitila boshlangan; nemis tili o'qituvchilarini Germaniyaga malaka oshirish kurslariga yuborish yo'lga qo'yilgan. Shu bilan birga matematika fanidan dars bergan.",
                "Nemis tilini chuqur o'qitish va o'qituvchilar malakasini oshirish tizimini boshlagan rahbar.",
            ),
            (
                "seed:lp:zaripova",
                "zaripova",
                "Zaripova Galina Garipovna",
                "zaripova-galina-garipovna",
                1978,
                1985,
                "1978–1985",
                30,
                133,
                "1978–1985-yillarda maktabni boshqargan. Ta'limni rivojlantirish, maktab mavqeini yuksaltirish uchun harakat qilgan; nemis tili o'qitilishini rivojlantirishga va salohiyatli nemis tili o'qituvchilari bilan ta'minlashga erishgan.",
                "Nemis tili o'qituvchilari bilan ta'minlash va ta'lim sifatini mustahkamlash.",
            ),
            (
                "seed:lp:oqilova",
                "oqilova",
                "Oqilova Mohira Oripovna",
                "oqilova-mohira-oripovna",
                1985,
                1986,
                "1985–1986",
                40,
                141,
                "1985–1986-yillarda maktabni boshqargan sardorlardan biri. O'z ishiga mas'ul, har bir o'qituvchining dars berish metodlarigacha nazorat qilgan, har bir o'quvchining har tomonlama bilim olishini ta'minlagan talabchan rahbar va ustoz.",
                "Qisqa muddatli rahbarlik davrida intizom va o'quv sifatiga e'tibor qaratgan.",
            ),
            (
                "seed:lp:ibragimov",
                "ibragimov",
                "Ibragimov Sayfullo Abdullaevich",
                "ibragimov-sayfullo-abdullaevich",
                1987,
                1997,
                "1987–1997",
                50,
                173,
                "1987–1997-yillarda maktab ta'limini boshqargan. Rahbarlik davri O'zbekiston mustaqillikka erishgan davrga to'g'ri kelgan: darsliklar o'zgargan, lotin alifbosiga o'tilgan, maktab to'liq o'zbek sinflaridan iborat bo'lgan. Germaniya elchixonasi bilan dastlabki madaniy aloqalar o'rnatilgan; germaniyalik o'qituvchi Yurgen Rayss kontrakt asosida taklif etilgan. Tojik sinflari ham tashkil etilgan.",
                "Mustaqillik davrida maktabni isloh qilish va Germaniya bilan aloqalarni boshlash.",
            ),
            (
                "seed:lp:fayzullaeva",
                "fayzullaeva",
                "Fayzullaeva Mohira Ismatovna",
                "fayzullaeva-mohira-ismatovna",
                1997,
                2002,
                "1997–2002",
                60,
                178,
                "1997–2002-yillarda maktab rahbarligini qabul qilgan. Ta'lim tizimiga yangilik va islohotlarni tadbiq etishda fidoyilik ko'rsatgan. Rahbarligida bank sinflari ochilgan, matematika va bank ishi chuqurlashtirilgan reja asosida o'qitilgan. Germaniyaning Bonn shahridagi Beethoven-Gymnasium bilan «o'quvchilar almashish» loyihasi amalga oshirilgan; 100 dan ortiq o'quvchi va o'qituvchi Germaniyaga safar qilgan.",
                "Bank sinflari va Bonn bilan o'quvchilar almashinuvi loyihasini boshlash.",
            ),
            (
                "seed:lp:nizomova",
                "nizomova",
                "Nizomova Munira Badriddinovna",
                "nizomova-munira-badriddinovna",
                2002,
                2004,
                "2002–2004",
                70,
                184,
                "2002–2004-yillarda maktab sardori vazifasini sidqidildan bajargan. Rahbarlik davrida Germaniya maktablari bilan madaniy aloqalar davom ettirilgan. 2002-yil mart oyida Bonn shahri hokimi Berbel Dikmann maktabda tantanali kutib olingan; Navro'z bayrami va milliy qadriyatlar namoyish etilgan. Nemis tili chuqur o'qitiladigan sinflar ochilgan.",
                "Bonn bilan madaniy aloqalarni davom ettirish va nemis tili sinflarini kengaytirish.",
            ),
            (
                "seed:lp:radjabova",
                "radjabova",
                "Radjabova Zamira Istamovna",
                "radjabova-zamira-istamovna",
                2004,
                None,
                "2004–",
                80,
                190,
                "2004-yildan beri maktab direktori lavozimida ishlab kelmoqda. Rahbarligida maktab «yilning namunali maktabi» va «zamonaviy maktab» maqomlarini oldi; Germaniya maktablari bilan hamkorlik loyihalari davom ettirildi, yangi loyihalar boshlandi. Maktab kapital ta'mirdan chiqarildi, zamonaviy o'quv jihozlari bilan ta'minlandi. Maktab Fridrix Shiller nomi bilan atalishga munosib deb e'tirof etildi.",
                "Zamonaviy maktab infratuzilmasi, Bonn va Axen bilan hamkorlik, PASCH loyihasi.",
            ),
        ]
        for (
            key,
            short,
            full_name,
            slug,
            start_year,
            end_year,
            period_text,
            order,
            paragraph,
            biography,
            contribution,
        ) in directors:
            obj = self._wf(
                LeadershipProfile,
                key,
                {
                    "full_name": full_name,
                    "original_name": full_name,
                    "slug": slug,
                    "role": LeadershipProfile.Role.DIRECTOR,
                    "role_detail": "Maktab direktori",
                    "start_year": start_year,
                    "end_year": end_year,
                    "period_text": period_text,
                    "biography": biography,
                    "contribution": contribution,
                    "is_current": False,
                    "order": order,
                    "image": None,
                },
                paragraph=paragraph,
                note=(
                    f"Manba: doc_b, {paragraph}-paragraf. "
                    "2026-yil holatiga ko'ra amaldalik alohida tasdiqlanishi kerak."
                    if short == "radjabova"
                    else f"Manba: doc_b, {paragraph}-paragraf."
                ),
            )
            self.directors[short] = obj

        deputies = [
            (
                "seed:lp:xatamova",
                "xatamova",
                "Xatamova Oliya Sayfullayevna",
                "xatamova-oliya-sayfullayevna",
                "1990–2013; 2019–",
                90,
                33,
                "Chet tillar bo'yicha direktor o'rinbosari, nemis tili o'qituvchisi. 1963–1973-yillarda 4-maktabda o'qigan, keyin xorijiy tillar fakultetini tugatgan. 1990–2013-yillarda va 2019-yildan boshlab maktabda ishlagan. «Mening maktabim» xotira kitobining to'plovchisi va muallifi.",
                "Xalqaro hamkorlik aloqalarini yo'lga qo'yish va nemis tili o'qitish.",
            ),
            (
                "seed:lp:mirshaeva",
                "mirshaeva",
                "Mirshaeva (Xojiyeva) Mohira Nazarovna",
                "mirshaeva-xojiyeva-mohira-nazarovna",
                "Aniq yillar ko'rsatilmagan",
                100,
                44,
                "Maktabning ilk bitiruvchisi va ilk o'qituvchilaridan biri. Uzoq yillar nemis tili o'qituvchisi, nemis tili bo'yicha direktor o'rinbosari bo'lib ishlagan. 1970-yilda Buxoro davlat pedagogika institutining chet tillar bo'limini tugatgan.",
                "Nemis tili o'qitish va maktabning ilk an'analarini shakllantirish.",
            ),
        ]
        for (
            key,
            short,
            full_name,
            slug,
            period_text,
            order,
            paragraph,
            biography,
            contribution,
        ) in deputies:
            obj = self._wf(
                LeadershipProfile,
                key,
                {
                    "full_name": full_name,
                    "original_name": full_name,
                    "slug": slug,
                    "role": LeadershipProfile.Role.DEPUTY,
                    "role_detail": "Direktor o'rinbosari",
                    "start_year": None,
                    "end_year": None,
                    "period_text": period_text,
                    "biography": biography,
                    "contribution": contribution,
                    "is_current": False,
                    "order": order,
                    "image": None,
                },
                paragraph=paragraph,
                note=f"Manba: doc_b, {paragraph}-paragraf.",
            )
            self.directors[short] = obj
        self._say(f"Rahbarlar arxivi: {len(self.directors)} ta profil.")

    def _seed_partnerships(self) -> None:
        partners = [
            (
                "seed:pa:beethoven",
                "beethoven",
                "Beethoven-Gymnasium, Bonn",
                "beethoven-gymnasium-bonn",
                "Germaniya",
                "DE",
                "Bonn",
                Partnership.Kind.SCHOOL,
                "2000-yillar",
                "2003",
                2000,
                2003,
                1560,
                "Bonn shahridagi Beethoven-Gymnasium bilan «O'quvchilar almashish» loyihasi. 100 dan ortiq o'quvchi va o'qituvchi Germaniyaga safar qilgan, nemis oilalarida yashagan.",
                "Birinchi yirik xalqaro hamkorlik loyihasi. Loyiha 2003-yilgacha davom etgan; o'zbek va nemis oilalari o'rtasidagi do'stlik davom etgan.",
                "beethoven",
            ),
            (
                "seed:pa:emilie",
                "emilie",
                "Emilie-Heyermann-Schule, Bonn",
                "emilie-heyermann-schule-bonn",
                "Germaniya",
                "DE",
                "Bonn",
                Partnership.Kind.SCHOOL,
                "2000-yillar",
                "Loyiha yakunlangan",
                2000,
                None,
                1578,
                "Bonn shahridagi Emilie-Heyermann-Schule bilan SPICE ekologiya loyihasi: energiyani iqtisod qilish va tabiiy resurslardan oqilona foydalanish. Maktab tomiga quyosh panellari o'rnatilgan.",
                "Loyiha Germaniya Ekologiya vazirligi, Yevropa Ittifoqi, BMT va UNESCO nazoratida bo'lgan. Maktab «21-asr maktabi» nomiga sazovor bo'lgan.",
                "spice_award",
            ),
            (
                "seed:pa:inda",
                "inda",
                "Inda-Gymnasium, Aachen",
                "inda-gymnasium-aachen",
                "Germaniya",
                "DE",
                "Aachen",
                Partnership.Kind.SCHOOL,
                "2023",
                "",
                2023,
                None,
                1921,
                "Axen shahridagi Inda-Gymnasium bilan «O'quvchi va o'qituvchilar almashish» loyihasi. 2023-yil avgustida hamkorlik bitimi tuzilgan; oktyabrda 15 o'quvchi va 3 o'qituvchi Buxoroga kelgan.",
                "2024-yil aprelda 14 nafar o'quvchi va 2 nafar o'qituvchi Axenga jo'nab ketgan. Loyiha «VITAMIN.DE» jurnalida yoritilgan.",
                "inda_slide",
            ),
            (
                "seed:pa:goethe",
                "goethe",
                "Goethe-Institut, Toshkent",
                "goethe-institut-toshkent",
                "Germaniya",
                "DE",
                "Toshkent",
                Partnership.Kind.INSTITUTION,
                "2018",
                "",
                2018,
                None,
                1791,
                "Toshkentdagi Goethe-Institut bilan PASCH — «Kelajak maktablari hamkorligi» loyihasi. O'quvchilar Goethe sertifikatlariga tayyorlanadi, teatr kunlari va seminarlar o'tkaziladi.",
                "2018-yildan beri 150 nafardan ortiq o'quvchi Goethe sertifikatiga ega bo'lgan. PASCH loyihasi davom etmoqda.",
                "sign",
            ),
            (
                "seed:pa:embassy",
                "embassy",
                "Germaniya Federativ Respublikasi elchixonasi, Toshkent",
                "germaniya-elchixonasi-toshkent",
                "Germaniya",
                "DE",
                "Toshkent",
                Partnership.Kind.INSTITUTION,
                "1990-yillar",
                "",
                None,
                None,
                658,
                "Mustaqillikning dastlabki yillarida Toshkentda ochilgan Germaniya elchixonasi bilan aloqalar o'rnatilgan. Elchixona o'quv adabiyotlari, texnik vositalar bilan yordam bergan; Yurgen Rayss va boshqa mutaxassislar taklif etilgan.",
                "Elchixona orqali Goethe-Institut va boshqa ta'lim tashkilotlari bilan aloqalar yo'lga qo'yilgan.",
                "beethoven",
            ),
            (
                "seed:pa:bonn-city",
                "bonn_city",
                "Buxoro — Bonn birodar shaharlari",
                "buxoro-bonn-birodar-shaharlar",
                "Germaniya",
                "DE",
                "Bonn",
                Partnership.Kind.CITY,
                "2000-yillar",
                "",
                2000,
                None,
                1541,
                "Buxoro shahar hokimi K. J. Kamolov va Bonn shahri hokimi Berbel Dikmann tomonidan rasmiy bitim imzolangan. Buxoro va Bonn birodar shaharlar deb e'lon qilingan.",
                "Bitim madaniy, iqtisodiy va ijtimoiy aloqalarni yo'lga qo'yishga asos bo'lgan; maktab hamkorligi shu kontekstda rivojlangan.",
                "building",
            ),
            (
                "seed:pa:pasch",
                "pasch",
                "PASCH — Kelajak maktablari hamkorligi",
                "pasch-kelajak-maktablari-hamkorligi",
                "Germaniya",
                "DE",
                "Toshkent",
                Partnership.Kind.INSTITUTION,
                "2018",
                "",
                2018,
                None,
                1791,
                "Goethe-Institut tashabbusi bilan 2018-yilda PASCH loyihasiga kiritilgan. Loyiha nemis tilini jonli muloqot va loyihalar orqali rivojlantirishga qaratilgan.",
                "O'quvchilar «yosh jurnalist», «yosh rejissyor», «yosh rassom» loyihalarida qatnashadi; Germaniyada yozgi lagerlarga taklif etiladi.",
                "sign",
            ),
        ]
        for (
            key,
            short,
            name,
            slug,
            country,
            country_code,
            city,
            kind,
            start_text,
            end_text,
            start_year,
            end_year,
            paragraph,
            summary,
            description,
            image_key,
        ) in partners:
            obj = self._wf(
                Partnership,
                key,
                {
                    "name": name,
                    "original_name": name,
                    "slug": slug,
                    "country": country,
                    "country_code": country_code,
                    "city": city,
                    "kind": kind,
                    "start_text": start_text,
                    "end_text": end_text,
                    "start_year": start_year,
                    "end_year": end_year,
                    "summary": summary,
                    "description": description,
                    "projects_summary": description,
                    "status_note": (
                        "Arxiv holatiga ko'ra; 2026-yildagi amaldagi holat "
                        "alohida tasdiqlanishi kerak."
                    ),
                    "image": self.assets.get(image_key),
                    "order": len(self.partners) + 1,
                },
                paragraph=paragraph,
                note=f"Manba: doc_b, {paragraph}-paragraf.",
            )
            self.partners[short] = obj
        self._say(f"Xalqaro hamkorlar: {len(self.partners)} ta.")

    # ------------------------------------------------------------------
    # history
    # ------------------------------------------------------------------
    def _seed_periods(self) -> None:
        periods = [
            (
                "seed:hp:1954-1963",
                "p1",
                "Tashkil topish va dastlabki yillar",
                "tashkil-topish-va-dastlabki-yillar",
                1954,
                1963,
                "Rus va o'zbek sinflari",
                23,
                "Maktab 1954–1955 o'quv yilida ochilgan. Dastlab rus va o'zbek sinflari tashkil etilgan; maktab Alisher Navoiy nomi bilan atalgan.",
                "Maktab shahar markazida joylashgani sabab 2–3-sinflarga boshqa maktablardan ham o'quvchilar kelgan. Yuqori sinf o'quvchilariga kasb-hunar o'rgatish yo'lga qo'yilgan.",
                "building",
            ),
            (
                "seed:hp:1963-1978",
                "p2",
                "Nemis tili ixtisoslashuvi",
                "nemis-tili-ixtisoslashuvi",
                1963,
                1978,
                "Birinchi xorijiy til",
                492,
                "1963–1964 o'quv yilidan nemis tili o'qitila boshlandi. Shtelli Ye. F. tashabbusi bilan KID do'stlik klubi tashkil etildi; maktab viloyatda yagona nemis tiliga ixtisoslashgan maktabga aylandi.",
                "Nemis tili dastlab 5-sinfdan, keyinchalik 2-sinfdan chuqur o'qitilgan; haftada 5–6 soat ajratilgan. Germaniya maktablari bilan xat almashinuvi va delegatsiyalar tashrifi yo'lga qo'yilgan.",
                "sign",
            ),
            (
                "seed:hp:1978-1991",
                "p3",
                "Yangi bino va barqaror rivojlanish",
                "yangi-bino-va-barqaror-rivojlanish",
                1978,
                1991,
                "1976-yil zilzilasi va qayta qurish",
                532,
                "1976-yil zilzilasi maktab binosiga zarar yetkazdi; 1978-yilda yangi bino qurildi. 1990-yilgacha maktab Alisher Navoiy nomi bilan atalgan.",
                "Zilziladan keyin darslar maktab hovlisida davom etgan. 1978-yilda keng, yorug' sinfxonalar, fan kabinetlari va laboratoriyalardan iborat yangi bino qurilgan.",
                "building",
            ),
            (
                "seed:hp:1991-2004",
                "p4",
                "Mustaqillik davri",
                "mustaqillik-davri",
                1991,
                2004,
                "Yangi imkoniyatlar",
                658,
                "Rus sinflari yopildi, o'zbek sinflari to'liq shakllandi. Germaniya elchixonasi va Goethe-Institut bilan aloqalar o'rnatildi; Yurgen Rayss va boshqa mutaxassislar ishladi.",
                "1991-yilda O'zbekiston mustaqillikka erishdi. Lotin alifbosiga o'tish, darsliklarni yangilash kabi islohotlar maktab ta'limiga ta'sir ko'rsatdi. 1994–2000-yillarda germaniyalik o'qituvchi Yurgen Rayss nemis tilidan dars bergan.",
                "beethoven",
            ),
            (
                "seed:hp:2004-2025",
                "p5",
                "Zamonaviy maktab",
                "zamonaviy-maktab",
                2004,
                2025,
                "Xalqaro hamkorlik va yangi imkoniyatlar",
                190,
                "Radjabova Z. I. rahbarligida maktab «Eng zamonaviy maktab» deb e'tirof etildi, Bonn va Axen bilan loyihalar davom ettirildi, PASCH va Goethe sertifikatlari rivojlandi.",
                "Maktab kapital ta'mirdan chiqarildi, zamonaviy o'quv jihozlari bilan ta'minlandi. 2018-yilda PASCH loyihasiga qo'shildi; 2023-yilda Inda-Gymnasium bilan hamkorlik boshlandi.",
                "gate",
            ),
        ]
        for order, (
            key,
            short,
            title,
            slug,
            start_year,
            end_year,
            subtitle,
            paragraph,
            summary,
            description,
            image_key,
        ) in enumerate(periods, start=1):
            obj = self._wf(
                HistoricalPeriod,
                key,
                {
                    "title": title,
                    "slug": slug,
                    "start_year": start_year,
                    "end_year": end_year,
                    "subtitle": subtitle,
                    "summary": summary,
                    "description": description,
                    "order": order,
                    "image": self.assets.get(image_key),
                    "is_editorial_periodisation": True,
                },
                paragraph=paragraph,
                note=f"Manba: doc_b, {paragraph}-paragraf. Davr chegaralari tahririy.",
            )
            self.periods[short] = obj
        self._say("Tarixiy davrlar yaratildi.")

    def _seed_history_events(self) -> None:
        event_paragraphs = {
            "seed:he:1954": 23,
            "seed:he:1963": 492,
            "seed:he:1965": 131,
            "seed:he:1976": 2320,
            "seed:he:1978": 532,
            "seed:he:1985": 142,
            "seed:he:1987": 174,
            "seed:he:1991": 658,
            "seed:he:1994": 660,
            "seed:he:1997": 179,
            "seed:he:2000": 1560,
            "seed:he:2002": 185,
            "seed:he:2003": 1560,
            "seed:he:2004": 191,
            "seed:he:2010": 1772,
            "seed:he:2018": 1791,
            "seed:he:2023": 1921,
            "seed:he:2024": 3,
            "seed:he:2025": 1531,
            "seed:he:spice": 1770,
            "seed:he:axen-visit": 1991,
            "seed:he:axen-trip": 2046,
            "seed:he:schiller": 2113,
            "seed:he:21school": 1770,
            "seed:he:modern": 2115,
        }
        events = [
            (
                "seed:he:1954",
                "1954",
                "Maktab ilk o'quvchilarini qabul qildi",
                "maktab-ilk-oquvchilarini-qabul-qildi",
                1954,
                "1954–1955 o'quv yili",
                "p1",
                "Buxoro shahridagi 4-maktab 1954–1955 o'quv yilida ilk o'quvchilarini qabul qilgan. Dastlab rus va o'zbek sinflari tashkil etilgan.",
                "Maktab shahar markazida joylashgani sabab 2–3-sinflarga boshqa maktablardan ham o'quvchilar kelgan. Maktabga Alisher Navoiy nomi berilgan. Yuqori sinf o'quvchilariga kasb-hunar o'rgatish yo'lga qo'yilgan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.MILESTONE,
                True,
                1,
                "building",
                [],
                [],
            ),
            (
                "seed:he:1963",
                "1963",
                "Nemis tili o'qitila boshlandi",
                "nemis-tili-oqitila-boshlandi",
                1963,
                "1963–1964 o'quv yili",
                "p2",
                "1963–1964 o'quv yilidan maktabda birinchi xorijiy til — nemis tili o'qitila boshlandi. Avval 5-sinfdan, keyinchalik 2-sinfdan chuqur o'qitish yo'lga qo'yildi.",
                "Nemis tili alohida o'quv rejasi asosida haftada 5–6 soat o'tilgan. Chuqur o'qitish tashabbusi nemis tili o'qituvchisi Ye. F. Shtelliga tegishli. Shtelli tashabbusi bilan KID xalqaro do'stlik klubi tashkil etilgan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.MILESTONE,
                True,
                2,
                "sign",
                [],
                [],
            ),
            (
                "seed:he:1965",
                "1965-aminova",
                "Aminova Mohira Murodovna maktabni boshqardi",
                "aminova-mohira-murodovna-maktabni-boshqardi",
                1965,
                "1965–1978",
                "p2",
                "1965–1978-yillarda maktabni Aminova Mohira Murodovna boshqargan. Uning rahbarligida nemis tili 2-sinfdan chuqur o'qitila boshlandi.",
                "Aminova o'qituvchilarga dars metodikasini o'rgatishda yordam bergan, nemis tili o'qituvchilarini Germaniyaga malaka oshirish kurslariga yuborishni yo'lga qo'ygan. Shu bilan birga matematika fanidan dars bergan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.EVENT,
                False,
                3,
                "classroom",
                ["aminova"],
                [],
            ),
            (
                "seed:he:1976",
                "1976",
                "Zilzila maktab binosiga zarar yetkazdi",
                "zilzila-maktab-binosiga-zarar-yetkazdi",
                1976,
                "1976-yil",
                "p3",
                "1976-yilda qattiq zilzila bo'lib, maktab binosi ancha zarar ko'rgan. Darslar maktab hovlisida davom etgan.",
                "O'qituvchi S. S. Katayevaning xotiralariga ko'ra, partalar maktab hovlisiga chiqarilib, o'quvchilarga dars o'tilgan. Zilziladan keyin maktab binosi qayta qurilgan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.MILESTONE,
                True,
                4,
                "building",
                [],
                [],
            ),
            (
                "seed:he:1978",
                "1978",
                "Yangi maktab binosi qurildi",
                "yangi-maktab-binasi-qurildi",
                1978,
                "1978-yil",
                "p3",
                "1978-yilda eski bino o'rniga zamonaviy, keng va yorug' sinfxonalari, fan kabinetlari va laboratoriyalardan iborat yangi bino qurildi.",
                "Yangi bino o'quvchilarning har tomonlama bilim olishi uchun sharoit yaratdi. Sinfxonalar guruhlarga bo'lib dars o'tishga moslashtirilgan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.MILESTONE,
                True,
                5,
                "building",
                [],
                [],
            ),
            (
                "seed:he:1985",
                "1985-oqilova",
                "Oqilova Mohira Oripovna maktabni boshqardi",
                "oqilova-mohira-oripovna-maktabni-boshqardi",
                1985,
                "1985–1986",
                "p3",
                "1985–1986-yillarda maktabni Oqilova Mohira Oripovna boshqargan. U talabchan rahbar va ustoz sifatida intizom va o'quv sifatiga e'tibor qaratgan.",
                "Oqilova har bir o'qituvchining dars berish metodlarigacha nazorat qilgan, o'quvchilarning har tomonlama bilim olishini ta'minlagan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.EVENT,
                False,
                6,
                "hallway",
                ["oqilova"],
                [],
            ),
            (
                "seed:he:1987",
                "1987-ibragimov",
                "Ibragimov Sayfullo Abdullaevich maktabni boshqardi",
                "ibragimov-sayfullo-abdullaevich-maktabni-boshqardi",
                1987,
                "1987–1997",
                "p3",
                "1987–1997-yillarda maktabni Ibragimov Sayfullo Abdullaevich boshqargan. Bu davr mustaqillik davriga to'g'ri kelib, ta'lim tizimida katta o'zgarishlar bo'lgan.",
                "Darsliklar o'zgargan, lotin alifbosiga o'tilgan, maktab to'liq o'zbek sinflaridan iborat bo'lgan. Germaniya elchixonasi bilan aloqalar o'rnatilgan, Yurgen Rayss taklif etilgan, tojik sinflari tashkil etilgan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.EVENT,
                False,
                7,
                "beethoven",
                ["ibragimov"],
                ["embassy"],
            ),
            (
                "seed:he:1991",
                "1991",
                "Mustaqillik davri boshlandi",
                "mustaqillik-davri-boshlandi",
                1991,
                "1991-yil",
                "p4",
                "O'zbekiston mustaqillikka erishgach, maktab ta'limida ham yangi davr boshlandi: rus sinflari yopildi, o'zbek sinflari to'liq shakllandi.",
                "Mustaqillikning dastlabki yillarida Toshkentda Germaniya elchixonasi ochildi. Maktab ma'muriyati elchixona va Goethe-Institut bilan aloqalar o'rnatdi.",
                "Buxoro shahri",
                HistoricalEvent.Importance.MILESTONE,
                True,
                8,
                "sign",
                ["ibragimov"],
                ["embassy", "goethe"],
            ),
            (
                "seed:he:1994",
                "1994",
                "Yurgen Rayss nemis tilidan dars berdi",
                "yurgen-rayss-nemis-tilidan-dars-berdi",
                1994,
                "1994–2000",
                "p4",
                "Germaniya elchixonasi orqali germaniyalik o'qituvchi-mutaxassis Yurgen Rayss maktabga taklif etildi. U 1994–2000-yillarda nemis tilidan dars bergan.",
                "Yurgen Rayss darsdan keyin qo'shimcha kurslar tashkil qilgan, o'qituvchilarga metodik-amaliy yordam ko'rsatgan. Viloyatda birinchi bo'lib xorijlik mutaxassisning taklif qilinishi maktab obro'sini oshirgan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.EVENT,
                False,
                9,
                "classroom",
                ["ibragimov"],
                ["embassy"],
            ),
            (
                "seed:he:1997",
                "1997-fayzullaeva",
                "Fayzullaeva Mohira Ismatovna maktabni boshqardi",
                "fayzullaeva-mohira-ismatovna-maktabni-boshqardi",
                1997,
                "1997–2002",
                "p4",
                "1997–2002-yillarda maktabni Fayzullaeva Mohira Ismatovna boshqargan. Uning rahbarligida bank sinflari ochilgan va Bonn bilan o'quvchilar almashinuvi boshlangan.",
                "Bank sinflarida matematika va bank ishi chuqurlashtirilgan reja asosida o'qitilgan. «Yashil chiroq» ko'rik-tanlovida o'quvchilar Respublika bosqichida 4 marta g'olib bo'lgan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.EVENT,
                False,
                10,
                "library",
                ["fayzullaeva"],
                ["beethoven"],
            ),
            (
                "seed:he:2000",
                "2000-bonn",
                "Bonn bilan hamkorlik boshlandi",
                "bonn-bilan-hamkorlik-boshlandi",
                2000,
                "2000-yillar",
                "p4",
                "Buxoro va Bonn birodar shaharlar deb e'lon qilingach, maktab Bonn shahridagi Beethoven-Gymnasium bilan «O'quvchilar almashish» loyihasini boshladi.",
                "Loyihada 100 dan ortiq o'quvchi va o'qituvchi Germaniyaga safar qilgan, nemis oilalarida yashagan. Loyiha 2003-yilgacha davom etgan; o'zbek va nemis oilalari o'rtasidagi do'stlik davom etgan.",
                "Bonn, Germaniya",
                HistoricalEvent.Importance.MILESTONE,
                True,
                11,
                "exchange_slide",
                ["fayzullaeva"],
                ["beethoven", "bonn_city"],
            ),
            (
                "seed:he:2002",
                "2002-dikmann",
                "Bonn hokimi Berbel Dikmann maktabda",
                "bonn-hokimi-berbel-dikmann-maktabda",
                2002,
                "2002-yil mart",
                "p4",
                "2002-yil mart oyida Bonn shahri hokimi Berbel Dikmann xonim maktabda tantanali kutib olindi. Tashrif Navro'z bayrami bilan uyg'unlashgan.",
                "Mehmonga o'zbek urf-odatlari, milliy kiyimlar va Navro'z bayrami namoyish etilgan. O'quvchilarning nemis tilidagi chiqishlari alohida e'tiborga sazovor bo'lgan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.EVENT,
                False,
                12,
                "auditorium",
                ["nizomova"],
                ["bonn_city"],
            ),
            (
                "seed:he:2003",
                "2003-beethoven-end",
                "Beethoven-Gymnasium bilan almashinuv yakunlandi",
                "beethoven-gymnasium-bilan-almashinuv-yakunlandi",
                2003,
                "2003-yil",
                "p4",
                "Beethoven-Gymnasium bilan «O'quvchilar almashish» loyihasi 2003-yilgacha davom etdi. Loyiha yakunida ham o'zaro do'stlik aloqalari saqlanib qoldi.",
                "Loyiha doirasida o'quvchilar Germaniya ta'lim tizimi, oilalar turmush tarzi va urf-odatlari bilan tanishgan. Nemis o'quvchilari ham o'zbek oilalarida yashagan.",
                "Bonn, Germaniya",
                HistoricalEvent.Importance.EVENT,
                False,
                13,
                "beethoven",
                ["fayzullaeva"],
                ["beethoven"],
            ),
            (
                "seed:he:2004",
                "2004-radjabova",
                "Radjabova Zamira Istamovna direktor bo'ldi",
                "radjabova-zamira-istamovna-direktor-boldi",
                2004,
                "2004-yil",
                "p5",
                "2004-yildan boshlab Radjabova Zamira Istamovna maktab direktori lavozimida ishlab kelmoqda. Uning rahbarligida maktab yangi bosqichga ko'tarildi.",
                "Maktab «yilning namunali maktabi» va «zamonaviy maktab» maqomlarini oldi. Bonn va Axen bilan hamkorlik loyihalari davom ettirildi, PASCH loyihasi yo'lga qo'yildi.",
                "Buxoro shahri",
                HistoricalEvent.Importance.EVENT,
                False,
                14,
                "gate",
                ["radjabova"],
                [],
            ),
            (
                "seed:he:2010",
                "2010-expo",
                "SPICE loyihasi EXPO-2010 Shanxayda taqdim etildi",
                "spice-loyihasi-expo-2010-shanxayda-taqdim-etildi",
                2010,
                "2010-yil",
                "p5",
                "O'quvchilar Xitoyning Shanxay shahrida o'tkazilgan «EXPO-2010» xalqaro ko'rgazmasida SPICE loyihasini nemis tilida taqdim etishgan.",
                "Taqdimot ekologiya va energiya tejash mavzusidagi loyiha natijalarini xalqaro maydonda ko'rsatish imkonini bergan.",
                "Shanxay, Xitoy",
                HistoricalEvent.Importance.EVENT,
                False,
                15,
                "spice_award",
                ["radjabova"],
                ["emilie"],
            ),
            (
                "seed:he:2018",
                "2018-pasch",
                "PASCH loyihasiga qo'shildi",
                "pasch-loyihasiga-qoshildi",
                2018,
                "2018-yil",
                "p5",
                "2018-yilda Toshkentdagi Germaniya elchixonasi va Goethe-Institut tomonidan maktab «PASCH — kelajak maktablari hamkorligi» loyihasiga kiritildi.",
                "Loyiha o'quvchilarning intellektual rivojlanishi, jonli nemis tili muhitini yaratish va Goethe sertifikatlariga tayyorlashga qaratilgan. 2018-yildan beri 150 nafardan ortiq o'quvchi sertifikat olgan.",
                "Toshkent / Buxoro",
                HistoricalEvent.Importance.MILESTONE,
                True,
                16,
                "sign",
                ["radjabova"],
                ["goethe", "pasch"],
            ),
            (
                "seed:he:2023",
                "2023-inda",
                "Inda-Gymnasium bilan hamkorlik boshlandi",
                "inda-gymnasium-bilan-hamkorlik-boshlandi",
                2023,
                "2023-yil",
                "p5",
                "2023-yilda Axen shahridagi Inda-Gymnasium maktabga «O'quvchi va o'qituvchilar almashish» loyihasini taklif qildi. Avgustda hamkorlik bitimi tuzildi.",
                "2023-yil oktyabr oyida 15 nafar Inda-Gymnasium o'quvchisi va 3 nafar o'qituvchisi Buxoroga kelgan, nemis o'quvchilari o'zbek oilalariga joylashtirilgan. 2024-yil aprelda 14 nafar o'quvchi va 2 nafar o'qituvchi Axenga jo'nab ketgan.",
                "Buxoro / Aachen",
                HistoricalEvent.Importance.MILESTONE,
                True,
                17,
                "inda_slide",
                ["radjabova"],
                ["inda"],
            ),
            (
                "seed:he:2024",
                "2024-anniversary",
                "Maktabning 70 yillik yubileyi",
                "maktabning-70-yillik-yubileyi",
                2024,
                "2024–2025",
                "p5",
                "«Mening maktabim» xotira kitobi maktabning 70 yillik yubileyiga bag'ishlangan. Kitobda maktab tarixi, ustozlar xotiralari va fotoarxiv jamlangan.",
                "Kitobning to'plovchisi va muallifi Xatamova Oliya Sayfullayevna, muharriri filologiya fanlari doktori Axmedova Shoira Nematovna. Nashr 2024–2025-yillarda tayyorlangan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.MILESTONE,
                True,
                18,
                "book_cover",
                ["radjabova"],
                [],
            ),
            (
                "seed:he:2025",
                "2025-certificates",
                "100 dan ortiq o'quvchi xalqaro sertifikat oldi",
                "100-dan-ortiq-oquvchi-xalqaro-sertifikat-oldi",
                2025,
                "2024–2025 o'quv yili",
                "p5",
                "2024–2025 o'quv yilida 100 dan ortiq o'quvchi IELTS, Goethe A1–C1 va milliy sertifikatlarga ega bo'lgan.",
                "Xorijiy tillarni qiziqib o'rganayotgan o'quvchilar soni ortib bormoqda. Sertifikatlar bitiruvchilarning oliy o'quv yurtiga kirishida imtiyozli ahamiyatga ega.",
                "Buxoro shahri",
                HistoricalEvent.Importance.EVENT,
                False,
                19,
                "library",
                ["radjabova"],
                ["goethe"],
            ),
            (
                "seed:he:spice",
                "2000-spice",
                "SPICE ekologiya loyihasi boshlandi",
                "spice-ekologiya-loyihasi-boshlandi",
                2000,
                "2000-yillar",
                "p4",
                "Bonn shahridagi Emilie-Heyermann-Schule bilan «Energiyani iqtisod qilish, tabiiy resurslardan oqilona foydalanish» — SPICE loyihasi amalga oshirilgan.",
                "Loyiha Germaniya Ekologiya vazirligi, Yevropa Ittifoqi, BMT va UNESCO nazoratida bo'lgan. Maktab tomiga quyosh panellari o'rnatilgan; loyiha «21-asr maktabi» nominatsiyasiga sazovor bo'lgan.",
                "Buxoro / Bonn",
                HistoricalEvent.Importance.EVENT,
                False,
                20,
                "spice_sign",
                ["radjabova"],
                ["emilie"],
            ),
            (
                "seed:he:axen-visit",
                "2023-axen-visit",
                "Inda-Gymnasium o'quvchilari Buxoroda",
                "inda-gymnasium-oquvchilari-buxoroda",
                2023,
                "2023-yil oktyabr",
                "p5",
                "2023-yil oktyabr oyida 15 nafar Inda-Gymnasium o'quvchisi va 3 nafar o'qituvchisi maktabda kutib olindi. Nemis o'quvchilari o'zbek oilalariga joylashtirildi.",
                "Mehmonlar Buxoro tarixiy obidalarini ko'rishgan, darslarda ishtirok etishgan. Milliy kiyimlar ko'rgazmasi, konsert dasturi va pishiriqlar tanlovi o'tkazilgan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.EVENT,
                False,
                21,
                "inda_slide",
                ["radjabova"],
                ["inda"],
            ),
            (
                "seed:he:axen-trip",
                "2024-axen-trip",
                "14 o'quvchi Axenga jo'nadi",
                "14-oquvchi-axenga-jonadi",
                2024,
                "2024-yil aprel",
                "p5",
                "2024-yil aprelda 4-maktabning 14 nafar o'quvchisi 2 nafar o'qituvchi boshchiligida Axen shahriga jo'nab ketdi. Ular nemis oilalarida yashashdi.",
                "Tashrif Inda-Gymnasium bilan o'quvchi almashinuvi loyihasi doirasida amalga oshirilgan. Loyiha «VITAMIN.DE» jurnalida yoritilgan.",
                "Aachen, Germaniya",
                HistoricalEvent.Importance.EVENT,
                False,
                22,
                "inda_slide",
                ["radjabova"],
                ["inda"],
            ),
            (
                "seed:he:schiller",
                "schiller-name",
                "Maktab Fridrix Shiller nomi bilan ataldi",
                "maktab-fridrix-shiller-nomi-bilan-ateldi",
                None,
                "Aniq yil ko'rsatilmagan",
                "p5",
                "O'zbekiston Respublikasi Xalq ta'limi vazirligi taklifi va Germaniyaning Toshkentdagi elchixonasi qo'llab-quvvatlashi bilan maktab buyuk nemis faylasufi, dramaturg va shoir Fridrix Shiller nomi bilan atalishga munosib deb e'tirof etildi.",
                "Maktabning nemis tili va madaniyatiga ixtisoslashuvi, xalqaro hamkorlik loyihalari va nemis tili o'qitishdagi natijalari bu e'tirofga asos bo'lgan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.MILESTONE,
                False,
                23,
                "sign",
                ["radjabova"],
                [],
            ),
            (
                "seed:he:21school",
                "21-school",
                "Maktab «21-asr maktabi» deb e'tirof etildi",
                "maktab-21-asr-maktabi-deb-etirof-etildi",
                None,
                "SPICE loyihasi yakunida",
                "p5",
                "Germaniya Ekologiya vazirligi, Yevropa Ittifoqi va UNESCO tomonidan maktab «21-asr maktabi» deb e'tirof etildi.",
                "Maktab diplom, faxriy yorliq, bayroq va viveskalar bilan mukofotlangan. Bu e'tirof SPICE ekologiya loyihasining muvaffaqiyatli yakunlanishi natijasi bo'lgan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.EVENT,
                False,
                24,
                "spice_award",
                ["radjabova"],
                ["emilie"],
            ),
            (
                "seed:he:modern",
                "modern-school",
                "Maktab «Eng zamonaviy maktab» deb e'tirof etildi",
                "maktab-eng-zamonaviy-maktab-deb-etirof-etildi",
                None,
                "Aniq yil ko'rsatilmagan",
                "p5",
                "Maktab ta'limini rivojlantirish, o'quvchilarning bilim olishi uchun qulay va zamonaviy shart-sharoitlar yaratilgani sabab maktab «Eng zamonaviy maktab» deb e'tirof etildi.",
                "Sinfxonalar ta'mirlangan, zamonaviy o'quv jihozlari bilan jihozlangan. Maktab kapital ta'mirdan chiqarilgan.",
                "Buxoro shahri",
                HistoricalEvent.Importance.EVENT,
                False,
                25,
                "gate",
                ["radjabova"],
                [],
            ),
        ]
        for (
            key,
            short,
            title,
            slug,
            year,
            date_text,
            period_key,
            summary,
            body,
            location,
            importance,
            is_featured,
            sort_key,
            image_key,
            leader_keys,
            partner_keys,
        ) in events:
            obj = self._wf(
                HistoricalEvent,
                key,
                {
                    "title": title,
                    "slug": slug,
                    "year": year,
                    "date_text": date_text,
                    "period": self.periods.get(period_key),
                    "summary": summary,
                    "body": body,
                    "location": location,
                    "importance": importance,
                    "is_featured": is_featured,
                    "image": self.assets.get(image_key),
                    "sort_key": sort_key,
                },
                paragraph=event_paragraphs.get(key),
                note=(
                    f"Manba: doc_b, {event_paragraphs.get(key, '—')}-paragraf; "
                    f"voqea davri: {period_key}."
                ),
            )
            if leader_keys:
                obj.related_leadership.set(
                    [self.directors[name] for name in leader_keys if name in self.directors]
                )
            if partner_keys:
                obj.related_partnerships.set(
                    [self.partners[name] for name in partner_keys if name in self.partners]
                )
        self._say(f"Tarixiy voqealar: {len(events)} ta.")

    # ------------------------------------------------------------------
    # teachers, projects and achievements
    # ------------------------------------------------------------------
    def _seed_teachers(self) -> None:
        teachers = [
            (
                "seed:tp:shtelli",
                "shtelli",
                "Shtelli Yelizaveta Fyodorovna",
                "shtelli-yelizaveta-fyodorovna",
                TeacherProfile.Status.HISTORICAL,
                "Nemis tili",
                "Nemis tili o'qituvchisi, direktor o'rinbosari",
                "1963–yildan",
                494,
                "Nemis tilini chuqur o'qitish tashabbuskori. 1963–1964 o'quv yilidan nemis tili o'qitilishini yo'lga qo'ygan; KID xalqaro do'stlik klubini tashkil etgan. Germaniya maktablari bilan xat almashinuvi va delegatsiyalar tashrifini uyushtirgan.",
                "Nemis tili ixtisoslashuvining asoschisi; maktabning viloyatda yagona nemis tiliga ixtisoslashgan maktabga aylanishiga hissa qo'shgan.",
                10,
            ),
            (
                "seed:tp:mirshaeva",
                "mirshaeva",
                "Mirshaeva (Xojiyeva) Mohira Nazarovna",
                "mirshaeva-xojiyeva-mohira-nazarovna",
                TeacherProfile.Status.FORMER,
                "Nemis tili",
                "Nemis tili o'qituvchisi, direktor o'rinbosari",
                "1970–?",
                44,
                "Maktabning ilk bitiruvchisi va ilk o'qituvchilaridan biri. 1970-yilda Buxoro davlat pedagogika institutining chet tillar bo'limini tugatib, o'zi o'qigan maktabga qaytgan. Uzoq yillar nemis tili o'qituvchisi va nemis tili bo'yicha direktor o'rinbosari bo'lib ishlagan.",
                "Nemis tili o'qitish an'analarini davom ettirgan; birinchi bo'lib Germaniyaga malaka oshirish kursiga yuborilgan o'qituvchilardan.",
                20,
            ),
            (
                "seed:tp:mirxanova",
                "mirxanova",
                "Mirxanova (Shodiyeva) Svetlana Fayziyevna",
                "mirxanova-shodiyeva-svetlana-fayziyevna",
                TeacherProfile.Status.FORMER,
                "Rus tili va adabiyoti",
                "Rus tili va adabiyoti o'qituvchisi",
                "1964–?",
                78,
                "Maktabning ikkinchi bitiruvchisi. 1964-yilda oliygohni tugatib, 4-maktabga rus tili va adabiyoti o'qituvchisi bo'lib kelgan. Metod birlashma rahbari va kasaba uyushmasi raisi kabi jamoat ishlarini bajargan.",
                "Rus tili va adabiyoti o'qitish, o'quvchilarni olimpiadalarga tayyorlash.",
                30,
            ),
            (
                "seed:tp:saidova",
                "saidova",
                "Saidova Muslina Raximovna",
                "saidova-muslina-raximovna",
                TeacherProfile.Status.FORMER,
                "Boshlang'ich ta'lim",
                "Boshlang'ich sinf o'qituvchisi",
                "32 yil 4-maktabda",
                2290,
                "42 yillik pedagogik tajribaning 32 yilini 4-maktabda boshlang'ich sinf o'quvchilariga saboq berib o'tkazgan. 1982-yilda Namanganda Respublika o'qituvchilari konferensiyasida «Kuni uzaytirilgan guruh o'quvchilari bilimini o'yin uslublari orqali oshirish» kitobi bilan chiqish qilgan. 2000-yilda «Xalq maorifi a'lochisi» unvoniga sazovor bo'lgan.",
                "Boshlang'ich ta'limda o'yin uslublari va har bir o'quvchiga individual yondashuv.",
                40,
            ),
            (
                "seed:tp:tamayev",
                "tamayev",
                "Tamayev Roman Mixaylovich",
                "tamayev-roman-mixaylovich",
                TeacherProfile.Status.FORMER,
                "Matematika",
                "Matematika o'qituvchisi, o'quv-tarbiyaviy ishlar bo'yicha direktor o'rinbosari",
                "Aniq yillar ko'rsatilmagan",
                2298,
                "Matematika fani o'qituvchisi va o'quv-tarbiyaviy ishlar bo'yicha direktor o'rinbosari vazifasida ishlagan. O'quvchilar qalbiga yo'l topish, ularni qo'llab-quvvatlash bilan esda qolgan.",
                "Matematika o'qitish va o'quv-tarbiyaviy ishlarni tashkil etish.",
                50,
            ),
            (
                "seed:tp:katayeva",
                "katayeva",
                "Katayeva Svetlana Semyonovna",
                "katayeva-svetlana-semyonovna",
                TeacherProfile.Status.FORMER,
                "Rus tili va adabiyoti",
                "Rus tili va adabiyoti o'qituvchisi",
                "1974–?",
                2317,
                "1974-yilda pedagogika oliygohini tugatib, 4-maktabga rus tili fani o'qituvchisi bo'lib kelgan. 1976-yil zilzilasi paytida darslarni maktab hovlisida davom ettirgan. Aminova, Zaripova, Oqilova va Ibragimov rahbarligida ishlagan.",
                "Rus tili o'qitish va maktabning qiyin davrlarida dars jarayonini davom ettirish.",
                60,
            ),
            (
                "seed:tp:jorayeva",
                "jorayeva",
                "Jo'rayeva Manzura Shomurodovna",
                "jorayeva-manzura-shomurodovna",
                TeacherProfile.Status.FORMER,
                "Nemis tili",
                "Nemis tili o'qituvchisi",
                "40 yillik pedagogik tajriba",
                2340,
                "Nafaqadagi nemis tili fani o'qituvchisi, «Shuhrat» medali sohibi, 40 yillik pedagogik ish tajribasiga ega. Maktab bitiruvchisi; oliygohni tugatib, o'zi o'qigan maktabga qaytgan. Nemis tili o'qitishda Shtelli, Batrayev, Abbasova, Kitunova, Yevdokimova, Lavrenko kabi ustozlar bilan ishlagan.",
                "Nemis tili o'qitish va o'quvchilarni Germaniya bilan tanishtirish.",
                70,
            ),
            (
                "seed:tp:vohidova",
                "vohidova",
                "Vohidova Salomat Vohidovna",
                "vohidova-salomat-vohidovna",
                TeacherProfile.Status.FORMER,
                "Ona tili va adabiyoti",
                "Ona tili va adabiyoti o'qituvchisi, boshlang'ich sinflar bo'yicha direktor o'rinbosari",
                "1978–?",
                2345,
                "1978-yilda Buxoro davlat pedagogika institutining o'zbek tili va adabiyoti fakultetini tugatgan. 1982-yildan 4-maktabda ishlagan. 1986–1996-yillarda boshlang'ich sinflar bo'yicha direktor o'rinbosari vazifasini bajargan. «Xalq ta'limi a'lochisi» unvoniga sazovor bo'lgan.",
                "Boshlang'ich ta'limni tashkil etish, ona tili va adabiyoti bo'yicha adabiy-badiiy tadbirlar.",
                80,
            ),
            (
                "seed:tp:xatamova",
                "xatamova",
                "Xatamova Oliya Sayfullayevna",
                "xatamova-oliya-sayfullayevna",
                TeacherProfile.Status.CURRENT,
                "Nemis tili",
                "Chet tillar bo'yicha direktor o'rinbosari, nemis tili o'qituvchisi",
                "1990–2013; 2019–",
                2781,
                "1963–1973-yillarda 4-maktabda o'qigan. Xorijiy tillar fakultetini tugatib, 1990–2013-yillarda va 2019-yildan boshlab maktabda nemis tili o'qituvchisi va chet tillar bo'yicha direktor o'rinbosari sifatida ishlagan. «Mening maktabim» xotira kitobining to'plovchisi va muallifi.",
                "Xalqaro hamkorlik aloqalarini yo'lga qo'yish, o'quvchilarni Germaniyaga yuborish va nemis tili o'qitish.",
                90,
            ),
            (
                "seed:tp:lavrenko",
                "lavrenko",
                "Lavrenko Ye. S.",
                "lavrenko-ye-s",
                TeacherProfile.Status.HISTORICAL,
                "Nemis tili",
                "Nemis tili o'qituvchisi, direktor o'rinbosari",
                "Aniq yillar ko'rsatilmagan",
                495,
                "Shtelli Ye. F. boshlagan nemis tili o'qitish ishini davom ettirgan o'qituvchilardan biri. Nemis tili bo'yicha direktor o'rinbosari sifatida ham ishlagan.",
                "Nemis tili o'qitish an'analarini davom ettirish.",
                100,
            ),
            (
                "seed:tp:djuraeva",
                "djuraeva",
                "Djuraeva M. Sh.",
                "djuraeva-m-sh",
                TeacherProfile.Status.HISTORICAL,
                "Nemis tili",
                "Nemis tili o'qituvchisi, direktor o'rinbosari",
                "Aniq yillar ko'rsatilmagan",
                495,
                "Nemis tili o'qituvchisi va nemis tili bo'yicha direktor o'rinbosari sifatida ishlagan. Shtelli boshlagan xalqaro aloqalar va nemis tili o'qitish ishini davom ettirgan.",
                "Nemis tili o'qitish va xalqaro aloqalar.",
                110,
            ),
            (
                "seed:tp:jumaeva",
                "jumaeva",
                "Jumaeva B. A.",
                "jumaeva-b-a",
                TeacherProfile.Status.HISTORICAL,
                "Nemis tili",
                "Nemis tili o'qituvchisi",
                "Aniq yillar ko'rsatilmagan",
                495,
                "Nemis tili o'qituvchisi. Shtelli Ye. F. tashabbusi bilan boshlangan nemis tili o'qitish va xalqaro hamkorlik ishida ishtirok etgan.",
                "Nemis tili o'qitish.",
                120,
            ),
            (
                "seed:tp:gafurova",
                "gafurova",
                "Gafurova Sh. A.",
                "gafurova-sh-a",
                TeacherProfile.Status.HISTORICAL,
                "Nemis tili",
                "Nemis tili o'qituvchisi, direktor o'rinbosari",
                "Aniq yillar ko'rsatilmagan",
                495,
                "Nemis tili o'qituvchisi va nemis tili bo'yicha direktor o'rinbosari sifatida ishlagan. Nemis tili o'qitishni rivojlantirishga hissa qo'shgan.",
                "Nemis tili o'qitish va metodik ishlar.",
                130,
            ),
        ]
        for (
            key,
            short,
            full_name,
            slug,
            status,
            subject_name,
            position,
            years_text,
            paragraph,
            biography,
            contribution,
            order,
        ) in teachers:
            obj = self._wf(
                TeacherProfile,
                key,
                {
                    "full_name": full_name,
                    "original_name": full_name,
                    "slug": slug,
                    "teacher_status": status,
                    "subject": self.subjects.get(subject_name),
                    "position": position,
                    "years_text": years_text,
                    "biography": biography,
                    "contribution": contribution,
                    "memorial": False,
                    "image": None,
                    "order": order,
                },
                paragraph=paragraph,
                note=(
                    f"Manba: doc_b, {paragraph}-paragraf. Faqat kasbiy faoliyati "
                    "nashr etilgan; shaxsiy aloqa ma'lumotlari kiritilmagan."
                ),
            )
            self.teachers[short] = obj
        self._say(f"Ustozlar arxivi: {len(self.teachers)} ta profil.")

    def _seed_projects(self) -> None:
        projects = [
            (
                "seed:ip:beethoven",
                "beethoven",
                "O'quvchilar almashinuvi — Beethoven-Gymnasium",
                "oquvchilar-almashinuvi-beethoven-gymnasium",
                "beethoven",
                2000,
                2003,
                "2000–2003",
                1560,
                "Bonn shahridagi Beethoven-Gymnasium bilan birinchi yirik xalqaro loyiha. O'quvchilar nemis oilalarida yashab, til va madaniyatni o'rgangan.",
                "Loyihada 100 dan ortiq o'quvchi va o'qituvchi qatnashgan. Nemis o'quvchilari ham o'zbek oilalarida yashagan. Loyiha 2003-yilgacha davom etgan.",
                "beethoven",
                1,
            ),
            (
                "seed:ip:spice",
                "spice",
                "SPICE — energiya va tabiiy resurslardan oqilona foydalanish",
                "spice-energiya-va-tabiiy-resurslardan-oqilona-foydalanish",
                "emilie",
                2000,
                None,
                "2000-yillar",
                1571,
                "Bonn shahridagi Emilie-Heyermann-Schule bilan ekologiya loyihasi. Maktabda «Ekologiya» klubi tashkil etilgan, quyosh energiyasidan foydalanish bo'yicha amaliy ishlar qilingan.",
                "Maktab tomiga quyosh panellari o'rnatilgan. Loyiha «21-asr maktabi» nominatsiyasiga sazovor bo'lgan; EXPO-2010 Shanxayda taqdim etilgan.",
                "spice_sign",
                2,
            ),
            (
                "seed:ip:pasch",
                "pasch",
                "PASCH — kelajak maktablari hamkorligi",
                "pasch-kelajak-maktablari-hamkorligi",
                "goethe",
                2018,
                None,
                "2018–",
                1791,
                "Goethe-Institut bilan PASCH loyihasi. O'quvchilar nemis tilini jonli muloqot, loyihalar va teatr tadbirlari orqali o'rganadi.",
                "2018-yildan beri 150 nafardan ortiq o'quvchi Goethe sertifikatiga ega bo'lgan. O'quvchilar Germaniyada yozgi lagerlarga taklif etiladi; «VITAMIN.DE» jurnalida yoritilgan.",
                "sign",
                3,
            ),
            (
                "seed:ip:inda",
                "inda",
                "Inda-Gymnasium bilan o'quvchi va o'qituvchilar almashinuvi",
                "inda-gymnasium-bilan-oquvchi-va-oqituvchilar-almashinuvi",
                "inda",
                2023,
                None,
                "2023–",
                1921,
                "Axen shahridagi Inda-Gymnasium bilan yangi almashinuv loyihasi. 2023-yil avgustida hamkorlik bitimi tuzilgan.",
                "2023-yil oktyabr: 15 o'quvchi va 3 o'qituvchi Buxoroda. 2024-yil aprel: 14 o'quvchi va 2 o'qituvchi Axenda. Loyiha «VITAMIN.DE» jurnalida yoritilgan.",
                "inda_slide",
                4,
            ),
            (
                "seed:ip:expo",
                "expo",
                "EXPO-2010 Shanxayda SPICE taqdimoti",
                "expo-2010-shanxayda-spice-taqdimoti",
                "emilie",
                2010,
                2010,
                "2010",
                1772,
                "O'quvchilar Xitoyning Shanxay shahrida o'tkazilgan «EXPO-2010» xalqaro ko'rgazmasida SPICE loyihasini nemis tilida taqdim etishgan.",
                "Taqdimot maktabning ekologiya va energiya tejash bo'yicha xalqaro tajribasini ko'rsatgan.",
                "spice_award",
                5,
            ),
        ]
        for (
            key,
            short,
            title,
            slug,
            partner_key,
            start_year,
            end_year,
            period_text,
            paragraph,
            summary,
            description,
            image_key,
            order,
        ) in projects:
            self._wf(
                InternationalProject,
                key,
                {
                    "title": title,
                    "slug": slug,
                    "partner": self.partners.get(partner_key),
                    "start_year": start_year,
                    "end_year": end_year,
                    "period_text": period_text,
                    "summary": summary,
                    "description": description,
                    "outcomes": description,
                    "image": self.assets.get(image_key),
                    "order": order,
                },
                paragraph=paragraph,
                note=f"Manba: doc_b, {paragraph}-paragraf.",
            )
        self._say(f"Xalqaro loyihalar: {len(projects)} ta.")

    def _seed_achievements(self) -> None:
        achievements = [
            (
                "seed:ac:goethe-150",
                "goethe-150",
                "Xalqaro Goethe sertifikatlari — 150 nafardan ortiq",
                "xalqaro-goethe-sertifikatlari-150-nafardan-ortiq",
                None,
                "2018–2024",
                "Til va xalqaro sertifikatlar",
                Achievement.Level.INTERNATIONAL,
                "2018-yildan beri PASCH loyihasi doirasida turli darajadagi Goethe sertifikatiga ega o'quvchilar soni 150 nafardan oshgan.",
                "150+",
                "Goethe-Zertifikat",
                "Maktab o'quvchilari",
                "",
                "sign",
                True,
                1,
                1871,
            ),
            (
                "seed:ac:certificates-2025",
                "certificates-2025",
                "2024–2025 o'quv yilida 100+ o'quvchi xalqaro va milliy sertifikat oldi",
                "2024-2025-oquv-yilida-100-oquvchi-sertifikat-oldi",
                2025,
                "2024–2025 o'quv yili",
                "Til va xalqaro sertifikatlar",
                Achievement.Level.INTERNATIONAL,
                "2024–2025 o'quv yilida 100 dan ortiq o'quvchi IELTS, Goethe A1–C1 va milliy sertifikatlarga ega bo'lgan.",
                "100+ o'quvchi",
                "IELTS / Goethe / milliy sertifikat",
                "Maktab o'quvchilari",
                "",
                "library",
                True,
                2,
                1531,
            ),
            (
                "seed:ac:spice-21",
                "spice-21",
                "SPICE loyihasi «21-asr maktabi» deb e'tirof etildi",
                "spice-loyihasi-21-asr-maktabi-deb-etirof-etildi",
                None,
                "SPICE loyihasi yakunida",
                "Xalqaro loyihalar",
                Achievement.Level.INTERNATIONAL,
                "Germaniya Ekologiya vazirligi, Yevropa Ittifoqi va UNESCO tomonidan maktab «21-asr maktabi» deb e'tirof etildi.",
                "Diplom, faxriy yorliq, bayroq",
                "«21-asr maktabi» nominatsiyasi",
                "Maktab jamoasi",
                "",
                "spice_award",
                True,
                3,
                1770,
            ),
            (
                "seed:ac:expo-2010",
                "expo-2010",
                "EXPO-2010 Shanxayda SPICE loyihasi taqdim etildi",
                "expo-2010-shanxayda-spice-loyihasi-taqdim-etildi",
                2010,
                "2010-yil",
                "Xalqaro loyihalar",
                Achievement.Level.INTERNATIONAL,
                "O'quvchilar Shanxaydagi «EXPO-2010» xalqaro ko'rgazmasida SPICE loyihasini nemis tilida taqdim etishgan.",
                "Xalqaro taqdimot",
                "EXPO-2010 ishtirokchisi",
                "Maktab jamoasi",
                "",
                "spice_award",
                False,
                4,
                1772,
            ),
            (
                "seed:ac:green-light",
                "green-light",
                "Respublika «Yashil chiroq» ko'rik-tanlovida 4 marta g'olib",
                "respublika-yashil-chiroq-korik-tanlovida-4-marta-golib",
                2002,
                "1997–2002",
                "Olimpiadalar va tanlovlar",
                Achievement.Level.NATIONAL,
                "1997–2002-yillar rahbariyati davrida o'quvchilar «Yashil chiroq» ko'rik-tanlovining Respublika bosqichida 4 marta g'olib bo'lishgan.",
                "4 marta Respublika g'olibi",
                "Respublika birinchi o'rinlari",
                "Maktab jamoasi",
                "",
                "sign",
                True,
                5,
                180,
            ),
            (
                "seed:ac:olympiads",
                "olympiads",
                "Nemis tili olimpiadalari va «Ifodali o'qish» tanlovlarida g'oliblar",
                "nemis-tili-olimpiadalari-va-ifodali-oqish-tanlovlarida-goliblar",
                None,
                "Manba nashr holatiga ko'ra",
                "Olimpiadalar va tanlovlar",
                Achievement.Level.NATIONAL,
                "O'quvchilar nemis tili fan olimpiadalari, «Ifodali o'qish» Respublika tanlovi va boshqa ko'rik-tanlovlarda g'olib bo'lishgan.",
                "Respublika va viloyat bosqichlari g'oliblari",
                "Diplom va sertifikatlar",
                "O'quvchilar jamoasi",
                (
                    "Manbada ismlar keltirilgan: Sharipov Mirfayz, Radjabova Feruza, "
                    "Ro'ziyeva Shahzoda, Karimova Sabrina, Mansurova Marjona, "
                    "O'ktamov Akbarshox, Amrullayeva Sabina, Botirova Kamilla, "
                    "Raupov Abdurashid, Olimov Amirbek. Ommaviy nashr etilmadi."
                ),
                "library",
                True,
                6,
                1320,
            ),
            (
                "seed:ac:ido",
                "ido",
                "Xalqaro nemis tili olimpiadasi (IDO) g'olibi",
                "xalqaro-nemis-tili-olimpiadasi-ido-golibi",
                None,
                "Manba nashr holatiga ko'ra",
                "Olimpiadalar va tanlovlar",
                Achievement.Level.INTERNATIONAL,
                "Germaniyaning Gamburg shahrida o'tkazilgan nemis tili fan olimpiadasida (IDO) maktab o'quvchisi g'olib bo'lgan.",
                "Xalqaro g'olib",
                "IDO g'olibi",
                "10-sinf o'quvchisi",
                "Manbada: 10-sinf o'quvchisi Usmonov Abdunosir. Ommaviy nashr etilmadi.",
                "sign",
                False,
                7,
                1320,
            ),
            (
                "seed:ac:sports",
                "sports",
                "Sport musobaqalarida g'oliblar",
                "sport-musobaqalarida-goliblar",
                None,
                "Manba nashr holatiga ko'ra",
                "Sport",
                Achievement.Level.NATIONAL,
                "Taekwondo, badiiy gimnastika, boks, dzyudo va ushu bo'yicha o'quvchilar shahar, viloyat va xalqaro musobaqalarda g'olib bo'lishgan.",
                "Shahar, viloyat va xalqaro g'oliblar",
                "Medal va diplomlar",
                "Maktab sportchilari",
                (
                    "Manbada ismlar keltirilgan: Xudaykulov Mirfayz, Ro'zimurodov "
                    "Boburshoh, Aburahmonova Shabnam, Qurbonov Diyorbek, "
                    "Tursunova Saidabegim, Sobirov Jahongir, Sharofov Shahobiddin. "
                    "Ommaviy nashr etilmadi."
                ),
                "sports",
                True,
                8,
                1421,
            ),
            (
                "seed:ac:modern-school",
                "modern-school",
                "Maktab «Eng zamonaviy maktab» deb e'tirof etildi",
                "maktab-eng-zamonaviy-maktab-deb-etirof-etildi",
                None,
                "Aniq yil ko'rsatilmagan",
                "Institut nomi va e'tirof",
                Achievement.Level.NATIONAL,
                "Ta'mirlangan, zamonaviy o'quv jihozlari bilan jihozlangan sinfxonalar va kompyuter xonalari sabab maktab «Eng zamonaviy maktab» deb e'tirof etildi.",
                "«Eng zamonaviy maktab» maqomi",
                "Maqom",
                "Maktab jamoasi",
                "",
                "gate",
                False,
                9,
                2115,
            ),
            (
                "seed:ac:leader-school",
                "leader-school",
                "Maktab «Eng peshqadam maktab»lardan biri deb e'tirof etildi",
                "maktab-eng-peshqadam-maktablardan-biri-deb-etirof-etildi",
                None,
                "Manba nashr holatiga ko'ra",
                "Institut nomi va e'tirof",
                Achievement.Level.NATIONAL,
                "Mahalliy OAV maktab faoliyatini televideniye orqali yoritib, maktabni «Eng peshqadam maktab»lardan biri deb e'tirof etgan.",
                "OAV e'tirofi",
                "«Eng peshqadam maktab»",
                "Maktab jamoasi",
                "",
                "gate",
                False,
                10,
                2177,
            ),
            (
                "seed:ac:theater",
                "theater",
                "Goethe-Institut bilan «Teatr kunlari» Respublika tadbiri",
                "goethe-institut-bilan-teatr-kunlari-respublika-tadbiri",
                None,
                "Manba nashr holatiga ko'ra",
                "Madaniy tadbirlar",
                Achievement.Level.NATIONAL,
                "Goethe-Institut bilan hamkorlikda «Teatr kunlari» Respublika miqyosidagi tadbir o'tkazilgan. Tadbir «Das beste Theaterstück des Jahres!» deb baholangan.",
                "Respublika miqyosidagi tadbir",
                "Eng yaxshi teatr spektakli",
                "Maktab teatri",
                "",
                "auditorium",
                False,
                11,
                1223,
            ),
            (
                "seed:ac:pasch-active",
                "pasch-active",
                "PASCH loyihasida faol ishtirok",
                "pasch-loyihasida-faol-ishtirok",
                None,
                "2018–2024",
                "Xalqaro loyihalar",
                Achievement.Level.INTERNATIONAL,
                "O'quvchilar PASCH loyihasining «yosh jurnalist», «yosh rejissyor», «yosh rassom» kabi kichik loyihalarida faol qatnashgan; Germaniyada yozgi lagerlarga taklif etilgan.",
                "Faol ishtirok",
                "PASCH ishtirokchisi",
                "Maktab o'quvchilari",
                (
                    "Manbada ismlar keltirilgan: Karimova Sabrina, Bafoyev Mirfayz, "
                    "Toshpo'latova Sevinch. Ommaviy nashr etilmadi."
                ),
                "sign",
                False,
                12,
                1791,
            ),
        ]
        for (
            key,
            short,
            title,
            slug,
            year,
            date_text,
            category_name,
            level,
            description,
            result,
            award,
            participant_display,
            participants_private,
            image_key,
            is_featured,
            order,
            paragraph,
        ) in achievements:
            self._wf(
                Achievement,
                key,
                {
                    "title": title,
                    "slug": slug,
                    "year": year,
                    "date_text": date_text,
                    "category": self.achievement_categories.get(category_name),
                    "level": level,
                    "description": description,
                    "result": result,
                    "award": award,
                    "participant_display": participant_display,
                    "participants_private": participants_private,
                    "image": self.assets.get(image_key),
                    "is_featured": is_featured,
                    "order": order,
                },
                paragraph=paragraph,
                note=(
                    f"Manba: doc_b, {paragraph}-paragraf. Shaxsiy ismlar va "
                    "aniq ballar ommaviy maydonda ko'rsatilmagan."
                ),
            )
        self._say(f"Yutuqlar: {len(achievements)} ta.")

    # ------------------------------------------------------------------
    # gallery, library, events, graduates
    # ------------------------------------------------------------------
    def _seed_gallery(self) -> None:
        albums = [
            (
                "seed:ga:building",
                "building",
                "Maktab binosi: tarix va bugun",
                "maktab-binasi-tarix-va-bugun",
                GalleryAlbum.Category.ARCHITECTURE,
                2024,
                "1954–2024",
                "Maktabning tarixiy binosi, zamonaviy darvozasi va nom lavhasi.",
                "building",
                True,
                1,
                262,
            ),
            (
                "seed:ga:library",
                "library",
                "Kutubxona va o'quv muhiti",
                "kutubxona-va-oquv-muhiti",
                GalleryAlbum.Category.SCHOOL_LIFE,
                2024,
                "2024",
                "Kutubxona, sinfxonalar, texnologiya xonasi va akt zal.",
                "library",
                True,
                2,
                1106,
            ),
            (
                "seed:ga:international",
                "international",
                "Xalqaro hamkorlik",
                "xalqaro-hamkorlik",
                GalleryAlbum.Category.INTERNATIONAL,
                2024,
                "2000–2024",
                "Bonn, PASCH va Axen bilan hamkorlik loyihalaridan tasvirlar.",
                "beethoven",
                True,
                3,
                1560,
            ),
            (
                "seed:ga:sports",
                "sports",
                "Sport va sog'lom turmush",
                "sport-va-soglom-turmush",
                GalleryAlbum.Category.SCHOOL_LIFE,
                2024,
                "2024",
                "Sport maydoni va yopiq sport zali.",
                "sports",
                True,
                4,
                1421,
            ),
            (
                "seed:ga:historical",
                "historical",
                "Tarixiy fotoarxiv",
                "tarixiy-fotoarxiv",
                GalleryAlbum.Category.HISTORICAL,
                1990,
                "1954–1990",
                "Maktabning dastlabki binosi va tarixiy nom lavhalari.",
                "building",
                False,
                5,
                262,
            ),
            (
                "seed:ga:anniversary",
                "anniversary",
                "Maktabning 70 yillik yubileyi",
                "maktabning-70-yillik-yubileyi",
                GalleryAlbum.Category.ANNIVERSARY,
                2024,
                "2024–2025",
                "70 yillik yubiley nashri va tantanali tadbirlar.",
                "book_cover",
                True,
                6,
                3,
            ),
        ]
        for (
            key,
            short,
            title,
            slug,
            category,
            year,
            year_text,
            description,
            cover_key,
            is_featured,
            order,
            paragraph,
        ) in albums:
            album = self._wf(
                GalleryAlbum,
                key,
                {
                    "title": title,
                    "slug": slug,
                    "category": category,
                    "year": year,
                    "year_text": year_text,
                    "description": description,
                    "cover": self.assets.get(cover_key),
                    "order": order,
                    "is_featured": is_featured,
                },
                paragraph=paragraph,
                note=f"Manba: doc_b, {paragraph}-paragraf.",
            )
            self.albums[short] = album

        gallery_items = [
            ("building", "building", "Maktabning tarixiy ikki qavatli binosi.", 1),
            ("building", "gate", "Maktabning zamonaviy kirish darvozasi.", 2),
            ("building", "sign", "Maktabning ikki tilli nom lavhasi.", 3),
            ("building", "hallway", "Maktab koridori.", 4),
            ("library", "library", "Kutubxona o'quv zali.", 1),
            ("library", "classroom", "Texnologiya va tikuvchilik xonasi.", 2),
            ("library", "craft", "Milliy hunarmandchilik xonasi.", 3),
            ("library", "auditorium", "Maktab akt zali.", 4),
            ("international", "beethoven", "Bonn shahridagi Beethoven-Gymnasium.", 1),
            ("international", "exchange_slide", "Birinchi o'quvchilar almashinuvi loyihasi.", 2),
            ("international", "spice_award", "SPICE loyihasi sertifikatlari.", 3),
            ("international", "inda_slide", "Inda-Gymnasium bilan almashinuv.", 4),
            ("sports", "sports", "Sport maydoni va sport zali.", 1),
            ("historical", "building", "Maktabning dastlabki binosi.", 1),
            ("historical", "sign", "Maktabning tarixiy nom lavhasi.", 2),
            ("anniversary", "book_cover", "70 yillik yubiley nashri uchun tarixiy bino tasviri.", 1),
            ("anniversary", "auditorium", "Tantanali tadbirlar o'tkaziladigan akt zal.", 2),
        ]
        for album_key, asset_key, caption, order in gallery_items:
            album = self.albums.get(album_key)
            asset = self.assets.get(asset_key)
            if not album or not asset:
                continue
            self._upsert(
                GalleryImage,
                {"album": album, "asset": asset},
                {"caption": caption, "order": order},
            )
        self._say(f"Galereya: {len(self.albums)} albom, {len(gallery_items)} surat.")

    def _seed_library(self) -> None:
        documents = [
            (
                "seed:ad:book",
                "book",
                "Mening maktabim — 70 yillik yubiley xotira kitobi",
                "mening-maktabim-70-yillik-yubiley-xotira-kitobi",
                ArchiveDocument.Category.ANNIVERSARY,
                "Xatamova Oliya Sayfullayevna",
                "Axmedova Shoira Nematovna",
                None,
                "2024–2025",
                "Maktabning 70 yillik yubileyiga bag'ishlangan xotira kitobi. Unda maktab tarixi, ustozlar xotiralari, bitiruvchilar va fotoarxiv jamlangan.",
                (
                    "«TARIXNI G'OLIBLAR YOZADI» — shu nom ostida boshlanuvchi "
                    "kitob Buxoro shahridagi 4-son o'rta umumta'lim maktabining "
                    "70 yillik yubileyiga bag'ishlanadi. Kitobda fidoyilik bilan "
                    "mehnat qilgan ustozlar, maktabning tashkil topgan kundan "
                    "bugunga qadar faoliyati va eng yorqin lahzalar qamrab olingan."
                ),
                "book_cover",
                1,
                3,
            ),
            (
                "seed:ad:history",
                "history",
                "Maktab tarixi: asosiy davrlar va voqealar",
                "maktab-tarixi-asosiy-davrlar-va-voqealar",
                ArchiveDocument.Category.HISTORY,
                "Tahririyat",
                "",
                None,
                "1954–2025",
                "Manbadagi tarixiy ocherk asosida tuzilgan qisqa sharh: tashkil topish, nemis tili ixtisoslashuvi, zilzila va yangi bino, mustaqillik davri.",
                (
                    "1954–1955 o'quv yilida maktab ilk o'quvchilarini qabul "
                    "qilgan. 1963–1964 o'quv yilidan nemis tili o'qitila "
                    "boshlangan. 1976-yil zilzilasidan so'ng 1978-yilda yangi "
                    "bino qurilgan. 1991-yildan keyin ta'lim tizimida yangi "
                    "islohotlar boshlangan."
                ),
                "building",
                2,
                23,
            ),
            (
                "seed:ad:memories",
                "memories",
                "Ustozlar xotiralari",
                "ustozlar-xotiralari",
                ArchiveDocument.Category.MEMORY,
                "Maktab arxivi",
                "",
                None,
                "2024",
                "Nafaqadagi ustozlarning maktab hayoti, darslari va shogirdlari haqidagi xotiralari.",
                (
                    "Kitobda Mirshaeva M. N., Mirxanova S. F., Saidova M. R., "
                    "Tamayev R. M., Katayeva S. S., Jo'rayeva M. Sh., Vohidova "
                    "S. V. kabi ustozlarning xotiralari keltirilgan. Ularda "
                    "maktabning dastlabki yillari, nemis tili o'qitish, zilzila "
                    "davri va mustaqillik yillari tasvirlangan."
                ),
                "auditorium",
                3,
                44,
            ),
            (
                "seed:ad:international",
                "international",
                "Xalqaro hamkorlik loyihalari: Bonn, PASCH, Axen",
                "xalqaro-hamkorlik-loyihalari-bonn-pasch-axen",
                ArchiveDocument.Category.PUBLICATION,
                "Tahririyat",
                "",
                None,
                "2000–2024",
                "Beethoven-Gymnasium, Emilie-Heyermann-Schule, Goethe-Institut va Inda-Gymnasium bilan hamkorlik loyihalarining qisqa tavsifi.",
                (
                    "Bonn bilan «O'quvchilar almashish» loyihasi 2003-yilgacha "
                    "davom etgan. SPICE ekologiya loyihasi «21-asr maktabi» "
                    "nominatsiyasiga sazovor bo'lgan. 2018-yilda PASCH loyihasi "
                    "boshlangan. 2023-yilda Inda-Gymnasium bilan yangi "
                    "almashinuv loyihasi tuzilgan."
                ),
                "beethoven",
                4,
                1560,
            ),
            (
                "seed:ad:library",
                "library",
                "Maktab kutubxonasi fondi",
                "maktab-kutubxonasi-fondi",
                ArchiveDocument.Category.METHODICAL,
                "Maktab kutubxonasi",
                "",
                None,
                "2024",
                "Kutubxona fondi 2 492 dona adabiyotdan iborat. Fond badiiy, metodik adabiyotlar va entsiklopediyalar bilan boyitilmoqda.",
                (
                    "Bugungi maktab kutubxonasi o'z kitob fondiga ega. "
                    "O'quvchilar darsdan bo'sh vaqtlarida kutubxona zalida "
                    "kitob mutolaa qilish imkoniyatiga ega. Fond hajmi "
                    "2 492 dona deb ko'rsatilgan."
                ),
                "library",
                5,
                1106,
            ),
        ]
        for (
            key,
            short,
            title,
            slug,
            category,
            author,
            editor,
            publication_year,
            year_text,
            summary,
            body,
            cover_key,
            order,
            paragraph,
        ) in documents:
            self._wf(
                ArchiveDocument,
                key,
                {
                    "title": title,
                    "slug": slug,
                    "category": category,
                    "author": author,
                    "editor": editor,
                    "publication_year": publication_year,
                    "year_text": year_text,
                    "summary": summary,
                    "body": body,
                    "cover": self.assets.get(cover_key),
                    "rights_status": ArchiveDocument.Rights.EXCERPT_ONLY,
                    "rights_note": (
                        "Manba nashridan faqat qisqa parcha va bibliografik "
                        "ma'lumot; to'liq matn yuklab olish uchun ruxsat yo'q."
                    ),
                    "allow_download": False,
                    "pages": None,
                    "order": order,
                },
                paragraph=paragraph,
                note=f"Manba: doc_b, {paragraph}-paragraf.",
            )
        self._say(f"Kutubxona va arxiv: {len(documents)} ta nashr.")

    def _seed_public_events(self) -> None:
        events = [
            (
                "seed:ev:inda-2023",
                "inda-2023",
                "Inda-Gymnasium o'quvchilari Buxoroda",
                "inda-gymnasium-oquvchilari-buxoroda",
                "Xalqaro tashrif",
                "2023-yil oktyabr",
                "Buxoro shahri",
                "15 nafar nemis o'quvchisi va 3 nafar o'qituvchi maktabda kutib olindi.",
                "Nemis o'quvchilari o'zbek oilalariga joylashtirildi. Ular Buxoro tarixiy obidalarini ko'rishdi, darslarda ishtirok etishdi. Milliy kiyimlar ko'rgazmasi, konsert dasturi va pishiriqlar tanlovi o'tkazildi.",
                "inda_slide",
                1991,
            ),
            (
                "seed:ev:axen-2024",
                "axen-2024",
                "14 o'quvchi Axenga jo'nadi",
                "14-oquvchi-axenga-jonadi-2024",
                "Xalqaro tashrif",
                "2024-yil aprel",
                "Aachen, Germaniya",
                "14 nafar o'quvchi va 2 nafar o'qituvchi Inda-Gymnasium bilan almashinuv loyihasida qatnashdi.",
                "O'quvchilar nemis oilalarida yashashdi, Inda-Gymnasium darslarida ishtirok etishdi. Loyiha «VITAMIN.DE» jurnalida yoritilgan.",
                "inda_slide",
                2046,
            ),
            (
                "seed:ev:theater",
                "theater",
                "Goethe-Institut bilan «Teatr kunlari»",
                "goethe-institut-bilan-teatr-kunlari",
                "Madaniy tadbir",
                "Manba nashr holatiga ko'ra",
                "Toshkent / Buxoro",
                "Goethe-Institut bilan hamkorlikda «Teatr kunlari» Respublika miqyosidagi tadbir o'tkazildi.",
                "Tadbir «Das beste Theaterstück des Jahres!» deb baholandi. O'quvchilar nemis tilida spektakl taqdim etishdi.",
                "auditorium",
                1223,
            ),
            (
                "seed:ev:spice",
                "spice",
                "SPICE loyihasi yakunlandi",
                "spice-loyihasi-yakunlandi",
                "Uchrashuv",
                "2000-yillar",
                "Buxoro / Bonn",
                "Bonn shahridagi Emilie-Heyermann-Schule bilan ekologiya loyihasi muvaffaqiyatli yakunlandi.",
                "Maktab «21-asr maktabi» nominatsiyasiga sazovor bo'ldi, diplom, faxriy yorliq va bayroq bilan mukofotlandi. Maktab tomiga quyosh panellari o'rnatildi.",
                "spice_award",
                1770,
            ),
            (
                "seed:ev:anniversary",
                "anniversary",
                "Maktabning 70 yillik yubileyi",
                "maktabning-70-yillik-yubileyi-tadbir",
                "Yubiley",
                "2024–2025",
                "Buxoro shahri",
                "«Mening maktabim» xotira kitobi maktabning 70 yillik yubileyiga bag'ishlandi.",
                "Kitobda maktab tarixi, ustozlar xotiralari, bitiruvchilar va fotoarxiv jamlangan. Nashrning to'plovchisi va muallifi Xatamova Oliya Sayfullayevna.",
                "book_cover",
                3,
            ),
            (
                "seed:ev:beethoven",
                "beethoven",
                "Beethoven-Gymnasium bilan almashinuv yakunlandi",
                "beethoven-gymnasium-bilan-almashinuv-yakunlandi-tadbir",
                "Xalqaro tashrif",
                "2003-yil",
                "Bonn, Germaniya",
                "Beethoven-Gymnasium bilan «O'quvchilar almashish» loyihasi 2003-yilgacha davom etdi.",
                "Loyihada 100 dan ortiq o'quvchi va o'qituvchi qatnashgan. O'zbek va nemis oilalari o'rtasidagi do'stlik davom etgan.",
                "beethoven",
                1560,
            ),
        ]
        for (
            key,
            short,
            title,
            slug,
            category_name,
            date_text,
            location,
            excerpt,
            description,
            image_key,
            paragraph,
        ) in events:
            self._wf(
                Event,
                key,
                {
                    "title": title,
                    "slug": slug,
                    "category": self.event_categories.get(category_name),
                    "start_date": None,
                    "end_date": None,
                    "date_text": date_text,
                    "time_text": "",
                    "location": location,
                    "excerpt": excerpt,
                    "description": description,
                    "image": self.assets.get(image_key),
                    "is_historical": True,
                },
                paragraph=paragraph,
                note=f"Manba: doc_b, {paragraph}-paragraf. Tarixiy tadbir.",
            )
        self._say(f"Tarixiy tadbirlar: {len(events)} ta.")

    def _seed_graduates(self) -> None:
        graduates = [
            (
                "seed:gr:radjabova-marjona",
                "radjabova-marjona",
                "Radjabova Marjona",
                "BMTI dotsenti, filologiya fanlari bo'yicha falsafa doktori",
                "BMTI",
                2633,
                "Manbada bitiruvchi va olima sifatida ko'rsatilgan.",
            ),
            (
                "seed:gr:niyazova-zebiniso",
                "niyazova-zebiniso",
                "Niyazova Zebiniso",
                "Buxoro viloyati Turizm boshqarmasi PR-marketing va xalqaro aloqalar bo'limi boshlig'i",
                "Buxoro viloyati Turizm boshqarmasi",
                2633,
                "Manbada bitiruvchi va davlat xizmatchisi sifatida ko'rsatilgan.",
            ),
            (
                "seed:gr:zaripov-odil",
                "zaripov-odil",
                "Zaripov Odil Olimjonovich",
                "O'zbekiston Fanlar akademiyasi Tarix instituti dotsenti",
                "O'zbekiston Fanlar akademiyasi",
                2676,
                "Manbada bitiruvchi va tarixchi olim sifatida ko'rsatilgan.",
            ),
            (
                "seed:gr:murodova-zebiniso",
                "murodova-zebiniso",
                "Murodova Zebiniso",
                "Toshkent shahridagi «Navbatchi» nashriyoti muharriri",
                "«Navbatchi» nashriyoti",
                2695,
                "Manbada bitiruvchi va muharrir sifatida ko'rsatilgan.",
            ),
            (
                "seed:gr:mardanova-rano",
                "mardanova-rano",
                "Mardanova Ra'no",
                "Toshkent shahridagi NIUning iqtisodiyot va biznesni boshqarish dotsenti",
                "NIU",
                2695,
                "Manbada bitiruvchi va iqtisodchi olima sifatida ko'rsatilgan.",
            ),
            (
                "seed:gr:zaripova-dilnoza",
                "zaripova-dilnoza",
                "Zaripova Dilnoza Yashinovna",
                "Tibbiyot fanlari doktori, professor",
                "Tibbiyot",
                2733,
                "Manbada bitiruvchi va tibbiyot olimasi sifatida ko'rsatilgan.",
            ),
            (
                "seed:gr:shoyev-mirzohid",
                "shoyev-mirzohid",
                "Shoyev Mirzohid",
                "Nemis filologiyasi bo'yicha mutaxassis, o'qituvchi",
                "Germaniya (Brandenburg)",
                2783,
                "Manbada bitiruvchi va nemis tili o'qituvchisi sifatida ko'rsatilgan.",
            ),
            (
                "seed:gr:sayfullayeva-sabrinabonu",
                "sayfullayeva-sabrinabonu",
                "Sayfullayeva Sabrinabonu",
                "BDU xorijiy filologiya fakulteti bitiruvchisi, nemis tili o'qituvchisi",
                "Buxoro davlat universiteti",
                2812,
                "Manbada oltin medal sohibasi va xalqaro tanlov ishtirokchisi sifatida ko'rsatilgan.",
            ),
        ]
        for key, short, full_name, profession, workplace, paragraph, note in graduates:
            self._wf(
                GraduateProfile,
                key,
                {
                    "full_name": full_name,
                    "slug": short,
                    "graduation_year": None,
                    "graduation_text": "Aniq yil ko'rsatilmagan",
                    "profession": profession,
                    "workplace": workplace,
                    "biography": note,
                    "is_featured": False,
                    "image": None,
                    "order": len(self.refs) + 1,
                },
                paragraph=paragraph,
                public=False,
                note=(
                    f"Manba: doc_b, {paragraph}-paragraf. Shaxsning roziligi "
                    "bo'lmagunga qadar ommaviy nashr etilmaydi."
                ),
            )
        self._say(f"Bitiruvchilar: {len(graduates)} ta qoralama (ommaviy emas).")

    # ------------------------------------------------------------------
    # image review, conflicts, provenance
    # ------------------------------------------------------------------
    def _seed_image_reviews(self) -> None:
        # Neon is a remote database. One SELECT + INSERT per image would make
        # the seed needlessly slow, so image review rows are written in bulk.
        existing = {item.sha256: item for item in ImageReview.objects.all()}
        to_create: list[ImageReview] = []
        to_update: list[ImageReview] = []

        for image_id, mapping in self.image_map.items():
            asset = self.public_asset_ids.get(image_id)
            if asset:
                status = ImageReview.Status.APPROVED
                approved = True
                note = (
                    "Ommaviy nashr uchun tanlangan: bino, interyer yoki hujjat "
                    "tasviri; shaxslar aniqlanmaydi."
                )
            elif image_id in DIRECTOR_PORTRAIT_IDS:
                status = ImageReview.Status.PENDING
                approved = False
                note = (
                    "Rahbar portreti; shaxsning roziligi yoki arxiv ruxsati "
                    "tasdiqlanishi kerak."
                )
            elif image_id in GROUP_PHOTO_IDS:
                status = ImageReview.Status.PENDING
                approved = False
                note = (
                    "Guruh surati; shaxslar aniqlanishi mumkin. Ommaviy nashr "
                    "uchun rozilik talab etiladi."
                )
            else:
                status = ImageReview.Status.PENDING
                approved = False
                note = "Tanlanmagan; kontekst va shaxslar tekshirilmagan."

            item = existing.get(mapping["sha256"])
            created = item is None
            if created:
                item = ImageReview(sha256=mapping["sha256"])
            item.candidate_file = f"extracted/images/{image_id}"
            item.width = mapping.get("width", 0)
            item.height = mapping.get("height", 0)
            item.source_document = self.doc_b
            item.source_paragraph = mapping.get("paragraph")
            item.source_relationship_id = mapping.get("rId", "")
            item.caption_candidate = mapping.get("caption_candidate", "") or ""
            item.status = status
            item.publication_approved = approved
            item.media_asset = asset
            item.reviewer_notes = note
            if created:
                to_create.append(item)
            else:
                to_update.append(item)

        if to_create:
            ImageReview.objects.bulk_create(to_create, batch_size=200)
        if to_update:
            ImageReview.objects.bulk_update(
                to_update,
                fields=[
                    "candidate_file",
                    "width",
                    "height",
                    "source_document",
                    "source_paragraph",
                    "source_relationship_id",
                    "caption_candidate",
                    "status",
                    "publication_approved",
                    "media_asset",
                    "reviewer_notes",
                ],
                batch_size=200,
            )
        self._say(f"Surat tekshiruvi: {len(self.image_map)} ta yozuv.")

    def _seed_conflicts(self) -> None:
        conflicts = [
            {
                "field_name": "1986–1987 direktor oralig'i",
                "entity_type": "LeadershipProfile",
                "entity_slug": "director-1986-1987",
                "entity_title": "Direktorlar xronologiyasi",
                "value_a": "Oqilova Mohira Oripovna — 1985–1986",
                "value_b": "Ibragimov Sayfullo Abdullaevich — 1987–1997",
                "source_a": "doc_b, 0141–0142",
                "source_b": "doc_b, 0173–0174",
                "location_a": {"paragraph": 141},
                "location_b": {"paragraph": 173},
                "status": DataConflict.Status.OPEN,
                "resolution": (
                    "Manbada 1986–1987 oralig'idagi rahbar ko'rsatilmagan. "
                    "Qo'shimcha arxiv tekshiruvi talab etiladi."
                ),
            },
            {
                "field_name": "2026-yil holati",
                "entity_type": "LeadershipProfile",
                "entity_slug": "current-director-2026",
                "entity_title": "Radjabova Zamira Istamovna",
                "value_a": "2004-yildan beri maktab direktori",
                "value_b": "2026-yil holatiga ko'ra amaldaligi manbada tasdiqlanmagan",
                "source_a": "doc_b, 0190–0191",
                "source_b": "Tahririy tekshiruv",
                "location_a": {"paragraph": 191},
                "location_b": {},
                "status": DataConflict.Status.REVIEW,
                "resolution": (
                    "Saytda is_current=False. Rahbar 2026-yilda ham amalda "
                    "ekanligi rasmiy manbadan tasdiqlangach yangilanadi."
                ),
            },
            {
                "field_name": "Maktab nomi",
                "entity_type": "SchoolProfile",
                "entity_slug": "school-name",
                "entity_title": "Maktabning tarixiy va hozirgi nomi",
                "value_a": "Alisher Navoiy nomidagi 4-o'rta maktab (1990-yilgacha)",
                "value_b": "Fridrix Shiller nomidagi 4-son ixtisoslashtirilgan davlat umumta'lim maktabi",
                "source_a": "doc_b, 0024–0025",
                "source_b": "doc_b, 2113",
                "location_a": {"paragraph": 24},
                "location_b": {"paragraph": 2113},
                "status": DataConflict.Status.RESOLVED,
                "resolution": (
                    "Nom tarixiy ravishda o'zgargan; ikkalasi ham manbada "
                    "qayd etilgan. Sayt ikkala nomni ham ko'rsatadi."
                ),
                "resolved_value": (
                    "1990-yilgacha — Alisher Navoiy; bugun — Fridrix Shiller."
                ),
            },
            {
                "field_name": "Word nusxalari: paragraf soni",
                "entity_type": "SourceDocument",
                "entity_slug": "doc-variants",
                "entity_title": "Word hujjat variantlari",
                "value_a": "doc_a: 2865 paragraf",
                "value_b": "doc_b: 2831 paragraf",
                "source_a": "doc_a_structure.json",
                "source_b": "doc_b_structure.json",
                "location_a": {"source_key": "doc_a"},
                "location_b": {"source_key": "doc_b"},
                "status": DataConflict.Status.NOT_A_CONFLICT,
                "resolution": (
                    "Farq asosan bo'sh paragraflar va formatlashda; mazmuniy "
                    "ziddiyat aniqlanmadi. Import uchun doc_b asos qilib olindi."
                ),
            },
            {
                "field_name": "Word nusxalari: fayl hajmi",
                "entity_type": "SourceDocument",
                "entity_slug": "doc-variants",
                "entity_title": "Word hujjat variantlari",
                "value_a": "260 791 470 bayt",
                "value_b": "260 792 983 bayt",
                "source_a": "doc_a",
                "source_b": "doc_b",
                "location_a": {"source_key": "doc_a"},
                "location_b": {"source_key": "doc_b"},
                "status": DataConflict.Status.NOT_A_CONFLICT,
                "resolution": "Texnik/metadata farqi; matn mazmuni bir xil.",
            },
            {
                "field_name": "Tasvirlar nashri",
                "entity_type": "MediaAsset",
                "entity_slug": "image-publication-rights",
                "entity_title": "Fotoarxiv nashr ruxsati",
                "value_a": "Tasvirlar manba kitobida chop etilgan",
                "value_b": "Saytda ommaviy nashr uchun alohida rozilik yo'q",
                "source_a": "doc_b, fotoarxiv",
                "source_b": "Maxfiylik siyosati",
                "location_a": {},
                "location_b": {},
                "status": DataConflict.Status.OPEN,
                "resolution": (
                    "Faqat binolar, interyerlar va hujjat ko'rinishidagi "
                    "tasvirlar nashr etildi. Shaxsli suratlar admin "
                    "tekshiruvida qoldirildi."
                ),
            },
            {
                "field_name": "Attestatsiya ro'yxati maxfiyligi",
                "entity_type": "SourceDocument",
                "entity_slug": "attestation-xlsx",
                "entity_title": "Navbatdagi majburiy attestatsiya ro'yxati",
                "value_a": "38 qator pedagogning shaxsiy ma'lumoti",
                "value_b": "Ommaviy nashr etilmaydi",
                "source_a": "attestation_xlsx",
                "source_b": "Maxfiylik siyosati",
                "location_a": {"worksheet": "umumiyF.I.SH. (3)", "rows": 38},
                "location_b": {},
                "status": DataConflict.Status.RESOLVED,
                "resolution": (
                    "Faqat ichki tekshiruv uchun; saytga chiqarilmadi. "
                    "Importda outcome=excluded."
                ),
            },
        ]
        for item in conflicts:
            lookup = {
                "entity_type": item["entity_type"],
                "entity_slug": item["entity_slug"],
                "field_name": item["field_name"],
                "source_a": item["source_a"],
                "source_b": item["source_b"],
            }
            self._upsert(DataConflict, lookup, item)
        self._say(f"Ma'lumot ziddiyatlari: {len(conflicts)} ta.")

    def _seed_references(self) -> None:
        for ref in self.refs:
            obj = ref["obj"]
            paragraph = ref["paragraph"]
            content_type = ContentType.objects.get_for_model(obj)
            lookup = {
                "source_document": self.doc_b,
                "content_type": content_type,
                "object_id": obj.pk,
                "paragraph_index": paragraph,
            }
            defaults = {
                "record_type": obj._meta.model_name,
                "original_value": self.paragraphs.get(paragraph, ""),
                "display_value": str(obj)[:500],
                "verification_status": (
                    VerificationStatus.VERIFIED if ref["public"] else VerificationStatus.UNVERIFIED
                ),
                "publication_approval": (
                    ApprovalStatus.APPROVED if ref["public"] else ApprovalStatus.NOT_REQUESTED
                ),
                "note": ref["note"],
                "locator": {
                    "source_key": "doc_b",
                    "paragraph": paragraph,
                    "filename": self.doc_b.original_filename,
                },
            }
            self._upsert(SourceReference, lookup, defaults)

            import_key = f"seed:import:{content_type.model}:{obj.pk}:{paragraph}"
            original = {
                "source_key": "doc_b",
                "paragraph": paragraph,
                "source_text": self.paragraphs.get(paragraph, "")[:2000],
            }
            normalized = {
                "model": obj._meta.label,
                "title": str(obj)[:250],
                "public": bool(getattr(obj, "is_public", ref["public"])),
            }
            checksum = hashlib.sha256(
                json.dumps(
                    {"import_key": import_key, "original": original},
                    ensure_ascii=False,
                    sort_keys=True,
                ).encode("utf-8")
            ).hexdigest()
            ImportedRecord.objects.update_or_create(
                import_key=import_key,
                defaults={
                    "batch": self.batch,
                    "source_document": self.doc_b,
                    "entity_type": obj._meta.model_name,
                    "slug": getattr(obj, "slug", "") or "",
                    "original_json": original,
                    "normalized_json": normalized,
                    "source_location": {
                        "source_key": "doc_b",
                        "paragraph": paragraph,
                    },
                    "checksum": checksum,
                    "outcome": (
                        ImportedRecord.Outcome.CREATED
                        if ref["created"]
                        else ImportedRecord.Outcome.UPDATED
                    ),
                    "verification_status": (
                        VerificationStatus.VERIFIED if ref["public"] else VerificationStatus.UNVERIFIED
                    ),
                    "approval_status": (
                        ApprovalStatus.APPROVED if ref["public"] else ApprovalStatus.NOT_REQUESTED
                    ),
                    "published": bool(getattr(obj, "is_public", ref["public"])),
                    "note": "seed_authentic: manba paragrafidan yaratildi.",
                },
            )
        self._say(f"Manba havolalari: {len(self.refs)} ta.")

    def _seed_excluded_excel(self) -> None:
        ImportedRecord.objects.update_or_create(
            import_key="seed:excluded:attestation-2026",
            defaults={
                "batch": self.batch,
                "source_document": self.doc_xlsx,
                "entity_type": "confidential_teacher_list",
                "slug": "attestation-2026",
                "original_json": {
                    "worksheet": "umumiyF.I.SH. (3)",
                    "rows": 38,
                    "note": "Pedagoglarning shaxsiy ma'lumotlari.",
                },
                "normalized_json": {},
                "source_location": {
                    "worksheet": "umumiyF.I.SH. (3)",
                    "rows": 38,
                },
                "checksum": hashlib.sha256(b"attestation-2026-excluded").hexdigest(),
                "outcome": ImportedRecord.Outcome.EXCLUDED,
                "verification_status": VerificationStatus.UNVERIFIED,
                "approval_status": ApprovalStatus.NOT_REQUESTED,
                "published": False,
                "note": (
                    "Attestatsiya ro'yxati maxfiy; ommaviy nashr etilmadi. "
                    "Faqat ichki tekshiruv uchun."
                ),
            },
        )

    def _finish_batch(self) -> None:
        def count(model, public=False):
            manager = model.objects
            if public and hasattr(manager, "public"):
                return manager.public().count()
            return manager.count()

        self.summary = {
            "manba_hujjatlar": count(SourceDocument),
            "media_aktivlar": count(MediaAsset),
            "ommaviy_media": MediaAsset.objects.filter(
                is_public=True,
                review_status=MediaAsset.ReviewStatus.APPROVED,
                publication_approval=ApprovalStatus.APPROVED,
            ).count(),
            "surat_tekshiruvi": count(ImageReview),
            "kutilayotgan_suratlar": ImageReview.objects.filter(
                status=ImageReview.Status.PENDING
            ).count(),
            "maktab_faktlari": count(SchoolFact, True),
            "talim_yonalishlari": count(EducationalDirection, True),
            "tarixiy_davrlar": count(HistoricalPeriod, True),
            "tarixiy_voqealar": count(HistoricalEvent, True),
            "rahbarlar": count(LeadershipProfile, True),
            "ustozlar": count(TeacherProfile, True),
            "hamkorlar": count(Partnership, True),
            "xalqaro_loyihalar": count(InternationalProject, True),
            "yutuqlar": count(Achievement, True),
            "galereya_albomlari": count(GalleryAlbum, True),
            "kutubxona": count(ArchiveDocument, True),
            "tadbirlar": count(Event, True),
            "bitiruvchilar_qoralama": GraduateProfile.objects.exclude(
                status=PublicationStatus.PUBLISHED
            ).count(),
            "manba_havolalari": count(SourceReference),
            "import_yozuvlari": count(ImportedRecord),
            "ziddiyatlar": count(DataConflict),
            "ochiq_ziddiyatlar": DataConflict.objects.filter(
                status__in=[DataConflict.Status.OPEN, DataConflict.Status.REVIEW]
            ).count(),
        }
        self.batch.finished_at = timezone.now()
        self.batch.stats = self.summary
        self.batch.log = (
            "seed_authentic: doc_a, doc_b va attestation_xlsx ro'yxatga olindi; "
            "doc_b paragraflariga havolalar yaratildi; shaxsli suratlar "
            "admin tekshiruviga qoldirildi."
        )
        self.batch.save()
        AuditLog.log(
            None,
            "seed",
            None,
            "seed_authentic buyrug'i bajarildi.",
            metadata=self.summary,
        )

    def _print_summary(self) -> None:
        if self.dry_run:
            self.stdout.write(
                self.style.WARNING(
                    "SINOV REJIMI: barcha DB o'zgarishlari bekor qilindi; "
                    "media fayllar yozilmadi."
                )
            )
        else:
            self.stdout.write(self.style.SUCCESS("Seed muvaffaqiyatli yakunlandi."))
        for key, value in self.summary.items():
            self.stdout.write(f"  {key}: {value}")

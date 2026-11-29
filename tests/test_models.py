from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.core.models import (
    ApprovalStatus,
    PublicationStatus,
    VerificationStatus,
)
from apps.school.models import SchoolFact, Subject
from apps.teachers.models import TeacherProfile


class WorkflowVisibilityTests(TestCase):
    def _fact(self, label, **overrides):
        defaults = {
            "label": label,
            "value": "1",
            "status": PublicationStatus.PUBLISHED,
            "verification_status": VerificationStatus.VERIFIED,
            "approval_status": ApprovalStatus.APPROVED,
            "published_at": timezone.now(),
        }
        defaults.update(overrides)
        return SchoolFact.objects.create(**defaults)

    def test_public_requires_published_verified_and_approved(self):
        public = self._fact("Ommaviy")
        draft = self._fact("Qoralama", status=PublicationStatus.DRAFT)
        unverified = self._fact("Tekshirilmagan", verification_status=VerificationStatus.UNVERIFIED)
        unapproved = self._fact("Ruxsatsiz", approval_status=ApprovalStatus.NOT_REQUESTED)
        future = self._fact("Kelajakda", published_at=timezone.now() + timedelta(days=1))

        labels = set(SchoolFact.objects.public().values_list("label", flat=True))
        self.assertIn(public.label, labels)
        for item in (draft, unverified, unapproved, future):
            self.assertNotIn(item.label, labels)

    def test_teacher_status_does_not_replace_publication_status(self):
        subject = Subject.objects.create(name="Nemis tili")
        teacher = TeacherProfile.objects.create(
            full_name="Test Ustoz",
            teacher_status=TeacherProfile.Status.FORMER,
            subject=subject,
            status=PublicationStatus.PUBLISHED,
            verification_status=VerificationStatus.VERIFIED,
            approval_status=ApprovalStatus.APPROVED,
            published_at=timezone.now(),
        )

        self.assertEqual(teacher.get_teacher_status_display(), "Sobiq")
        self.assertEqual(teacher.get_status_display(), "E'lon qilingan")
        self.assertTrue(TeacherProfile.objects.public().filter(pk=teacher.pk).exists())

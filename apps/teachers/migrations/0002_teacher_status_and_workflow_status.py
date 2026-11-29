"""Separate the teacher employment status from the publication workflow.

`TeacherProfile` originally overrode the inherited `WorkflowModel.status`
field with a teacher-specific set of choices.  That made `.public()` always
return an empty queryset.  The teacher field is renamed and the workflow
`status` field is restored.
"""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("teachers", "0001_initial"),
    ]

    operations = [
        migrations.RenameField(
            model_name="teacherprofile",
            old_name="status",
            new_name="teacher_status",
        ),
        migrations.RemoveIndex(
            model_name="teacherprofile",
            name="teachers_te_status_a9ac15_idx",
        ),
        migrations.AlterField(
            model_name="teacherprofile",
            name="teacher_status",
            field=models.CharField(
                choices=[
                    ("current", "Hozirgi"),
                    ("former", "Sobiq"),
                    ("honorary", "Faxriy"),
                    ("historical", "Tarixiy"),
                    ("unknown", "Manbada aniqlanmagan"),
                ],
                db_index=True,
                default="unknown",
                help_text=(
                    "Ustozning maktabdagi holati. Nashr holati alohida "
                    "`status` maydonida."
                ),
                max_length=16,
            ),
        ),
        migrations.AddIndex(
            model_name="teacherprofile",
            index=models.Index(
                fields=["teacher_status", "full_name"],
                name="teachers_tstatus_name_idx",
            ),
        ),
        migrations.AddField(
            model_name="teacherprofile",
            name="status",
            field=models.CharField(
                choices=[
                    ("imported", "Import qilingan"),
                    ("draft", "Qoralama"),
                    ("needs_verification", "Tekshirish talab etiladi"),
                    ("verified", "Tekshirilgan"),
                    ("approved", "Nashrga ruxsat berilgan"),
                    ("published", "E'lon qilingan"),
                    ("archived", "Arxivlangan"),
                ],
                db_index=True,
                default="imported",
                max_length=32,
            ),
        ),
    ]

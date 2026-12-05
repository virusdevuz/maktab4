"""Central category registry for the editorial dashboard."""
from __future__ import annotations

from django import forms

from apps.achievements.models import AchievementCategory
from apps.announcements.models import AnnouncementCategory
from apps.events.models import EventCategory
from apps.news.models import NewsCategory, Tag


CATEGORY_TYPES = {
    "announcements": {
        "label": "E'lon toifalari",
        "short_label": "E'lonlar",
        "model": AnnouncementCategory,
        "related_name": "announcements",
        "icon": "megaphone",
        "fields": ["name", "order"],
    },
    "news": {
        "label": "Yangilik toifalari",
        "short_label": "Yangiliklar",
        "model": NewsCategory,
        "related_name": "articles",
        "icon": "newspaper",
        "fields": ["name", "order"],
    },
    "events": {
        "label": "Tadbir toifalari",
        "short_label": "Tadbirlar",
        "model": EventCategory,
        "related_name": "events",
        "icon": "calendar-days",
        "fields": ["name", "order"],
    },
    "achievements": {
        "label": "Yutuq toifalari",
        "short_label": "Yutuqlar",
        "model": AchievementCategory,
        "related_name": "achievements",
        "icon": "trophy",
        "fields": ["name", "description", "icon", "order"],
    },
    "tags": {
        "label": "Yangilik teglari",
        "short_label": "Teglar",
        "model": Tag,
        "related_name": "articles",
        "icon": "tag",
        "fields": ["name"],
    },
}

FIELD_LABELS = {
    "name": "Nomi",
    "order": "Tartib",
    "description": "Izoh",
    "icon": "Ikonka",
}

FIELD_WIDGETS = {
    "name": forms.TextInput(attrs={"placeholder": "Masalan, Ota-onalar"}),
    "order": forms.NumberInput(attrs={"min": 0}),
    "description": forms.Textarea(attrs={"rows": 3}),
    "icon": forms.TextInput(attrs={"placeholder": "award"}),
}


def category_form_class(kind):
    config = CATEGORY_TYPES[kind]
    return forms.modelform_factory(
        config["model"],
        fields=config["fields"],
        labels={name: FIELD_LABELS[name] for name in config["fields"]},
        widgets={name: FIELD_WIDGETS[name] for name in config["fields"] if name in FIELD_WIDGETS},
    )

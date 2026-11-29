"""Small utilities shared by public views."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime

from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.text import Truncator


UZ_APOSTROPHES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u02bb": "'", "\u02bc": "'", "`": "'", "ʻ": "'"})


def normalize_uz(text: str) -> str:
    """Normalize Uzbek apostrophes for search without changing stored values."""
    if not text:
        return ""
    return text.translate(UZ_APOSTROPHES).lower()


def search_variants(query: str) -> list[str]:
    q = normalize_uz(query.strip())
    if not q:
        return []
    variants = {q}
    # Common Latin/Cyrillic school-name variants.
    mapping = {
        "o'": "ў",
        "g'": "ғ",
        "sh": "ш",
        "ch": "ч",
        "yo": "ё",
        "yu": "ю",
        "ya": "я",
    }
    for latin, cyr in mapping.items():
        if latin in q:
            variants.add(q.replace(latin, cyr))
    return list(variants)


def plain_excerpt(text: str, length: int = 180) -> str:
    return Truncator(strip_tags(text or "").replace("\n", " ")).chars(length)


def ip_hash(request) -> str:
    ip = request.META.get("REMOTE_ADDR", "")
    return hashlib.sha256((ip + "|bukhara-school-4").encode()).hexdigest()[:32] if ip else ""


def year_from_text(value: str):
    if not value:
        return None
    m = re.search(r"(1[5-9]\d{2}|20\d{2})", str(value))
    return int(m.group(1)) if m else None


def date_or_none(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return None

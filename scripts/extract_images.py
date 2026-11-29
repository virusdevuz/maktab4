"""Extract and deduplicate authentic images from the school source documents.

- Extracts every embedded image from both Word documents.
- Deduplicates by SHA-256 (both documents contain identical media sets).
- Writes private originals, thumbnail contact sheets, and image_mapping.json.
- Never publishes anything automatically: all images start as "review_required".
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "private_sources"
EXTRACTED = PRIVATE / "extracted" / "images"
SHEETS = PRIVATE / "review" / "contact_sheets"
REPORTS = ROOT / "reports"

SOURCES = {
    "doc_a": Path(r"C:\Users\virus\Downloads\Telegram Desktop\Mening maktabim  to'liq  varianti (2).docx"),
    "doc_b": Path(r"C:\Users\virus\Downloads\Telegram Desktop\Mening maktabim  to'liq  varianti.docx"),
}


def load_structure(key):
    p = ROOT / "reports" / "_raw" / f"{key}_structure.json"
    return json.loads(p.read_text(encoding="utf-8"))


def main():
    EXTRACTED.mkdir(parents=True, exist_ok=True)
    SHEETS.mkdir(parents=True, exist_ok=True)
    structures = {k: load_structure(k) for k in SOURCES}
    seen: dict[str, dict] = {}
    records = []

    # Use doc_b paragraph order as primary because captions are cleaner.
    primary = structures["doc_b"]
    rel_map = {}
    with zipfile.ZipFile(SOURCES["doc_b"]) as z:
        rel_root = z.read("word/_rels/document.xml.rels")
        import xml.etree.ElementTree as ET
        for rel in ET.fromstring(rel_root):
            rel_map[rel.get("Id")] = rel.get("Target")

        paragraphs = {b["index"]: b for b in primary["blocks"] if b["kind"] == "paragraph"}
        ordered_images = []
        for b in primary["blocks"]:
            if b["kind"] == "paragraph":
                for img in b.get("images", []):
                    target = img.get("target")
                    if target:
                        ordered_images.append((b["index"], target.replace("\\", "/"), img.get("rId")))

        # Build sequence of text/image positions for proximity captions.
        seq = []
        for b in primary["blocks"]:
            if b["kind"] == "paragraph":
                if b["text"]:
                    seq.append(("text", b["index"], b["text"]))
                for img in b.get("images", []):
                    if img.get("target"):
                        seq.append(("image", b["index"], img["target"].replace("\\", "/"), img.get("rId")))

        def nearby_text(pos, before=2, after=3):
            words = []
            i = pos - 1
            while i >= 0 and len(words) < before:
                if seq[i][0] == "text":
                    words.insert(0, seq[i][2])
                i -= 1
            i = pos + 1
            n = 0
            while i < len(seq) and n < after:
                if seq[i][0] == "text":
                    words.append(seq[i][2])
                    n += 1
                i += 1
            return " | ".join(w for w in words if w)[:800]

        order = 0
        for pos, item in enumerate(seq):
            if item[0] != "image":
                continue
            _, pidx, target, rid = item
            media_name = "word/" + target
            try:
                data = z.read(media_name)
            except KeyError:
                continue
            order += 1
            digest = hashlib.sha256(data).hexdigest()
            caption = nearby_text(pos)
            if digest in seen:
                seen[digest]["occurrences"].append({"doc": "doc_b", "paragraph": pidx, "order": order})
                continue
            ext = Path(media_name).suffix.lower() or ".bin"
            out_name = f"img_{order:04d}_{digest[:8]}{ext}"
            out_path = EXTRACTED / out_name
            out_path.write_bytes(data)
            try:
                im = Image.open(io.BytesIO(data))
                width, height = im.size
                fmt = im.format
                rgb = im.convert("RGB")
                small = rgb.resize((32, 32))
                px = list(small.getdata())
                avg = tuple(sum(c[i] for c in px) // len(px) for i in range(3))
                white = sum(1 for r, g, b in px if r > 235 and g > 235 and b > 235) / len(px)
                colors = len(set(px))
            except Exception:
                width = height = 0
                fmt = ""
                avg = (0, 0, 0)
                white = 0
                colors = 0
            rec = {
                "id": out_name,
                "file": out_name,
                "sha256": digest,
                "bytes": len(data),
                "width": width,
                "height": height,
                "format": fmt,
                "avg_color": avg,
                "white_ratio": round(white, 3),
                "distinct_colors_32": colors,
                "paragraph": pidx,
                "rId": rid,
                "caption_candidate": caption,
                "source_document": "Mening maktabim  to'liq  varianti.docx",
                "source_paragraph": pidx,
                "occurrences": [{"doc": "doc_b", "paragraph": pidx, "order": order}],
                "review_status": "review_required",
                "publication_status": "not_approved",
                "identity_guess": None,
            }
            seen[digest] = rec
            records.append(rec)

    # Record images present in doc_a (same set expected).
    for b in structures["doc_a"]["blocks"]:
        if b["kind"] == "paragraph":
            for img in b.get("images", []):
                h = img.get("sha256")
                if h and h in seen:
                    seen[h]["occurrences"].append({"doc": "doc_a", "paragraph": b["index"]})
                elif h:
                    seen[h]["occurrences"].append({"doc": "doc_a", "paragraph": b["index"], "missing_primary": True})

    records.sort(key=lambda r: r["id"])
    mapping = {
        "source_documents": [str(p) for p in SOURCES.values()],
        "total_embedded_image_references": sum(r["width"] is not None for r in records),
        "unique_images": len(records),
        "duplicate_references": sum(len(r["occurrences"]) - 1 for r in records),
        "images": records,
    }
    (REPORTS / "image_mapping.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=1), encoding="utf-8")

    # Contact sheets: photos first? Keep source order, 36 per sheet, 260px thumbs.
    per_sheet, cols, thumb_w, thumb_h, label_h = 36, 6, 300, 220, 26
    rows = per_sheet // cols
    for si in range(0, len(records), per_sheet):
        chunk = records[si:si + per_sheet]
        sheet = Image.new("RGB", (cols * thumb_w, rows * (thumb_h + label_h)), "#101827")
        draw = ImageDraw.Draw(sheet)
        for idx, rec in enumerate(chunk):
            x = (idx % cols) * thumb_w
            y = (idx // cols) * (thumb_h + label_h)
            try:
                im = Image.open(EXTRACTED / rec["file"]).convert("RGB")
                im.thumbnail((thumb_w - 8, thumb_h - 8))
                sheet.paste(im, (x + (thumb_w - im.width) // 2, y + (thumb_h - im.height) // 2))
            except Exception:
                pass
            label = f"{rec['id'].split('_')[1]} {rec['width']}x{rec['height']}"
            draw.text((x + 5, y + thumb_h + 6), label, fill="#F4F7FF")
        out = SHEETS / f"sheet_{si//per_sheet + 1:02d}.jpg"
        sheet.save(out, quality=82)
        print("sheet", out.name, len(chunk))

    print(f"{len(records)} unique images extracted to {EXTRACTED}")
    print(f"{sum(len(r['occurrences'])-1 for r in records)} duplicate references")


if __name__ == "__main__":
    main()

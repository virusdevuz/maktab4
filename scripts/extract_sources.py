"""Extract structure (paragraphs, tables, image refs) from the source docx files.

Uses stdlib XML parsing so it works even on very large files without loading
the whole package into memory more than once. Writes audit JSON to reports/_raw.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
V = "{urn:schemas-microsoft-com:vml}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"

SOURCES = {
    "doc_a": r"C:\Users\virus\Downloads\Telegram Desktop\Mening maktabim  to'liq  varianti (2).docx",
    "doc_b": r"C:\Users\virus\Downloads\Telegram Desktop\Mening maktabim  to'liq  varianti.docx",
    "xlsx": r"C:\Users\virus\Downloads\Telegram Desktop\Navbatdagi Majburiy Attestatsiya (1).xlsx",
}


def para_text(p: ET.Element) -> str:
    parts = []
    for node in p.iter():
        if node.tag == W + "t" and node.text:
            parts.append(node.text)
        elif node.tag == W + "tab":
            parts.append("\t")
        elif node.tag in (W + "br", W + "cr"):
            parts.append("\n")
    return "".join(parts).strip()


def para_images(p: ET.Element) -> list[dict]:
    out = []
    for node in p.iter():
        rid = None
        if node.tag == A + "blip":
            rid = node.get(R + "embed") or node.get(R + "link")
        elif node.tag == V + "imagedata":
            rid = node.get(R + "id")
        if rid:
            out.append({"rId": rid})
    return out


def para_style(p: ET.Element) -> str:
    ppr = p.find(W + "pPr")
    if ppr is not None:
        st = ppr.find(W + "pStyle")
        if st is not None:
            return st.get(W + "val", "")
    return ""


def walk_blocks(container, counter, blocks, tbl_counter):
    for child in list(container):
        if child.tag == W + "p":
            counter["p"] += 1
            txt = para_text(child)
            imgs = para_images(child)
            blocks.append({
                "kind": "paragraph",
                "index": counter["p"],
                "style": para_style(child),
                "text": txt,
                "images": imgs,
            })
        elif child.tag == W + "tbl":
            tbl_counter["t"] += 1
            rows = []
            for tr in child.findall(W + "tr"):
                row = []
                for tc in tr.findall(W + "tc"):
                    cell_paras = []
                    for p in tc.iter(W + "p"):
                        t = para_text(p)
                        if t:
                            cell_paras.append(t)
                    row.append("\n".join(cell_paras))
                rows.append(row)
            blocks.append({
                "kind": "table",
                "index": tbl_counter["t"],
                "rows": rows,
            })
        elif child.tag == W + "sdt":
            content = child.find(W + "sdtContent")
            if content is not None:
                walk_blocks(content, counter, blocks, tbl_counter)
        else:
            # nested content such as textboxes
            if child.find(".//" + W + "p") is not None:
                walk_blocks(child, counter, blocks, tbl_counter)


def audit_doc(key, path, outdir: Path):
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        rels = {}
        rel_root = ET.fromstring(z.read("word/_rels/document.xml.rels"))
        for rel in rel_root:
            rels[rel.get("Id")] = rel.get("Target")
        media = {}
        for n in z.namelist():
            if n.startswith("word/media/"):
                data = z.read(n)
                media[n] = hashlib.sha256(data).hexdigest()
        root = ET.fromstring(z.read("word/document.xml"))
        body = root.find(W + "body")
        blocks = []
        counter = {"p": 0}
        tbl = {"t": 0}
        walk_blocks(body, counter, blocks, tbl)

        headers = {}
        for n in sorted(z.namelist()):
            if re.match(r"word/(header|footer)\d*\.xml", n):
                hroot = ET.fromstring(z.read(n))
                headers[n] = "\n".join(para_text(p) for p in hroot.iter(W + "p") if para_text(p))

        footnotes = {}
        for n in ("word/footnotes.xml", "word/endnotes.xml"):
            if n in names:
                froot = ET.fromstring(z.read(n))
                footnotes[n] = [para_text(p) for p in froot.iter(W + "p") if para_text(p)]

        rich = []
        for b in blocks:
            if b["kind"] == "paragraph":
                b["images"] = [
                    {"rId": i["rId"], "target": rels.get(i["rId"]), "sha256": media.get("word/" + rels.get(i["rId"], "").lstrip("/")) if rels.get(i["rId"]) else None}
                    for i in b["images"]
                ]
            rich.append(b)

        result = {
            "source_key": key,
            "filename": Path(path).name,
            "size_bytes": Path(path).stat().st_size,
            "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest() if Path(path).stat().st_size < 600_000_000 else None,
            "paragraph_count": counter["p"],
            "table_count": tbl["t"],
            "image_count": len(media),
            "headers_footers": headers,
            "footnotes": footnotes,
            "blocks": rich,
            "media_hashes": media,
        }
        outdir.mkdir(parents=True, exist_ok=True)
        out = outdir / f"{key}_structure.json"
        out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        print(key, "paragraphs", counter["p"], "tables", tbl["t"], "images", len(media), "->", out)
        return result


if __name__ == "__main__":
    outdir = Path(__file__).resolve().parents[1] / "reports" / "_raw"
    for key in ("doc_a", "doc_b"):
        audit_doc(key, SOURCES[key], outdir)

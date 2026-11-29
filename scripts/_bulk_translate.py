from pathlib import Path

labels = [
    "Tarix",
    "Rahbariyat",
    "Ustozlar",
    "Yutuqlar",
    "Xalqaro hamkorlik",
    "Galereya",
    "Kutubxona",
    "Bog‘lanish",
    "Yangiliklar",
    "Tadbirlar",
    "Maktab haqida",
    "Qidiruv",
    "Ta’lim",
    "Faktlar",
    "Loyihalar",
    "Maxfiylik",
    "Qulaylik",
    "Sayt xaritasi",
]
count = 0
for path in Path("templates").rglob("*.html"):
    source = path.read_text(encoding="utf-8")
    updated = source
    for label in labels:
        updated = updated.replace(f"<span>{label}</span>", f'<span>{{% tr "{label}" %}}</span>')
    if updated != source:
        path.write_text(updated, encoding="utf-8")
        count += 1
print("updated", count, "templates")

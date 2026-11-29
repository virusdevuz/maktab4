# AGENTS.md — loyiha qoidalari

Bu fayl kod ustida ishlaydigan har bir agent va dasturchi uchun majburiy
qoidalarni belgilaydi.

## 1. Manba ma'lumotiga sodiqlik

- Maktab statistikasi, sanalar, rahbarlar, ustozlar, yutuqlar, aloqa
  ma'lumotlari va yangiliklarni **faqat** `private_sources/originals/`
  hujjatlaridan yoki tasdiqlangan `SourceReference` yozuvlaridan oling.
- Manbada bo'lmagan raqam, sana, ism, telefon, manzil yoki voqeani
  **to'qima**. Noaniq joyni `DataConflict`, `source_note` yoki bo'sh maydon
  bilan ko'rsat.
- Har bir yangi ommaviy yozuv uchun `SourceReference` yarating: hujjat,
  paragraf (yoki Excel katakchasi), asl matn va tahririy izoh.
- Asl fayllarni o'zgartirmang, ko'chirmang yoki `static/` va `media/` ichiga
  qo'ymang. Nusxalar faqat `private_sources/` va `private_media/` da.

## 2. Maxfiylik

- O'quvchilarning ismi, aniq ballari, attestatsiya natijalari va shaxsiy
  aloqa ma'lumotlari ommaviy shablonlarga chiqmasin.
- Nomzod o'quvchi ismlarini `Achievement.participants_private` yoki boshqa
  admin-only maydonda saqlang; ommaviy maydonda umumiy tavsif bering
  (masalan, «10-sinf o'quvchisi»).
- Maxfiy Excel fayllar `confidentiality="confidential"` bo'lsin va
  `ImportedRecord.outcome="excluded"` bilan qayd etilsin.
- Shaxsli suratlar `ImageReview` navbatida qoladi. Ommaviy nashr faqat
  `MediaAsset.is_public=True`, `review_status="approved"` va
  `publication_approval="approved"` bo'lganda mumkin.
- `private_image` kabi fayl oqimlarida `PRIVATE_SOURCES_ROOT` dan tashqariga
  chiqishni tekshiring.

## 3. Nashr workflow'i

`WorkflowModel` uchta holatni ajratadi:

1. `status` — tahririy holat (`published`, `draft`, ...);
2. `verification_status` — fakt tekshiruvi (`verified`, `conflict`, ...);
3. `approval_status` — nashr ruxsati (`approved`, ...).

`.public()` faqat uchtasi ham ijobiy bo'lgan yozuvlarni qaytaradi. Yangi
modelda `status` nomini boshqa ma'noda qayta e'lon qilmang; `TeacherProfile`
dagi kabi holat maydonini `teacher_status` deb nomlang.

## 4. Kod uslubi

- Django 5.2+ / Python 3.12+ mosligini saqlang.
- Mavjud app tuzilishi, nomlash va shablon naqshlariga rioya qiling.
- Yangi CSS klasslarini `static/src/input.css` ga qo'shing va
  `npm run css:build` bilan qayta yig'ing.
- Vendor fayllarni CDN bilan almashtirmang; `static/vendor/` va Fontsource
  ishlatilsin.
- Migratsiyalarni qo'lda tahrirlaganda ma'lumot yo'qolmasligini tekshiring.
- `manage.py check`, `makemigrations --check` va `manage.py test tests`
  buyruqlarini o'zgarishdan keyin ishga tushiring.

## 5. Buyruqlar

```bash
python manage.py seed_authentic --dry-run
python manage.py seed_authentic
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test tests
npm run css:build
```

## 6. Hisobot

Har bir katta o'zgarishdan keyin `reports/import_report.md` va
`README.md` dagi haqiqiy sonlarni yangilang. «Taxminan», «manbada
ko'rsatilmagan» va «2026 holatiga ko'ra tasdiqlanmagan» kabi ogohlantirishlarni
o'chirmang.

# Ma'lumotlar va maxfiylik siyosati

## 1. Manba ierarxiyasi

1. **Asl hujjat** — `private_sources/originals/` ichidagi Word/Excel fayllar.
   Ular o'zgartirilmaydi va sayt orqali tarqatilmaydi.
2. **Chiqarilgan matn** — `reports/_raw/doc_b_text.txt`; paragraflar
   `SourceReference.paragraph_index` uchun asos.
3. **Tasvir mappingi** — `reports/image_mapping.json`; har bir tasvirning
   SHA-256, o'lchami, paragrafi va `rId` si.
4. **Tasdiqlangan yozuv** — `WorkflowModel` yozuvi; `status`, `verification_status`
   va `approval_status` bilan boshqariladi.
5. **Ommaviy ko'rinish** — faqat `.public()` queryset.

## 2. Ommaviy nashr shartlari

Yozuv ommaviy bo'lishi uchun:

- `status = published`;
- `verification_status = verified`;
- `approval_status = approved`;
- `published_at` bo'sh yoki o'tmishda.

Uchdan biri bo'lmasa, yozuv saytda ko'rinmaydi. Bu `WorkflowQuerySet.public()`
da markazlashtirilgan.

## 3. Shaxsiy ma'lumotlar

### O'quvchilar

- Ism, sinf, aniq ball, attestatsiya natijasi va shaxsiy aloqa ma'lumotlari
  ommaviy maydonlarga chiqmaydi.
- Yutuq sahifasida faqat umumiy tavsif: «10-sinf o'quvchisi», «maktab
  sportchilari», «o'quvchilar jamoasi».
- Ismlar `Achievement.participants_private` da saqlanadi; bu maydon faqat
  admin panelda ko'rinadi.

### Ustozlar va rahbarlar

- Faqat kasbiy faoliyat: lavozim, fan, yillar, hissa.
- Shaxsiy manzil, telefon, oilaviy ma'lumot yoki hozirgi yashash joyi
  kiritilmaydi.
- Hozirgi rahbar `is_current=True` faqat rasmiy tasdiqdan keyin qo'yiladi.

### Foydalanuvchi akkauntlari

- Ro'yxatdan o'tishda email, ism, familiya, nikname va parol so'raladi.
- Parol Django tomonidan xeshlangan holda saqlanadi; ochiq matnda saqlanmaydi.
- Email va nikname faqat kirish va akkauntni aniqlash uchun ishlatiladi.
- Akkaunt ma'lumotlari ommaviy sahifalarda ko'rsatilmaydi.
- Foydalanuvchi o'z akkauntini o'chirishni so'rashi mumkin; murojaat
  `contact` sahifasi orqali qabul qilinadi.
- Baza Neon PostgreSQL'da joylashgan; kirish faqat serverdagi maxfiy
  `DATABASE_URL` orqali amalga oshiriladi.

### Aloqa ma'lumotlari

Maktab manzili maktab tomonidan taqdim etilgan: **Улица Низомий, 1, Bukhara,
Узбекистан** (<https://maps.app.goo.gl/G1kdgYHMTkZwdRJZA>). Telefon va email
ommaviy ko'rsatilmaydi; ularning o'rniga quyidagi sahifalar havola qilinadi:

- Instagram: <https://www.instagram.com/buxoroshahar_4_maktab/reels/>
- Telegram: <https://t.me/navoiyschool>

`SiteSettings` va `SchoolProfile` maydonlarida telefon/email bo'sh qoldirilgan.

## 4. Tasvirlar

- `MediaAsset` faqat `is_public=True`, `review_status=approved` va
  `publication_approval=approved` bo'lsa ommaviy.
- Ommaviy tasvirlar: binolar, interyerlar, hujjatlar, sertifikatlar va
  tabiat/obida ko'rinishlari. Shaxslar aniqlanmaydigan kadrlar tanlangan.
- Portretlar va guruh suratlari `ImageReview` da; `publication_approved=False`.
- `ImageReview` yozuvi `candidate_file` ni `private_sources/` ichida saqlaydi;
  dashboard fayl oqimi rootdan tashqariga chiqishni bloklaydi.
- Asl tasvirlar `media/` ga ko'chirilmaydi; faqat optimallashtirilgan WebP
  nusxalari `media/public/assets/` da.

## 5. Maxfiy Excel

`Navbatdagi Majburiy Attestatsiya (1).xlsx` — pedagoglarning shaxsiy
ma'lumotlari. U:

- `SourceDocument.confidentiality = confidential`;
- `ImportedRecord.outcome = excluded`;
- ommaviy sahifalarda ko'rinmaydi;
- faqat ichki tekshiruv uchun ishlatiladi.

## 6. Ziddiyat va tuzatish

- Ikki manba bir xil faktni boshqacha bersa, `DataConflict` yaratiladi.
- Ochiq ziddiyat saytning «Manbalar» sahifasida ko'rsatiladi.
- Tuzatish uchun admin panelda yozuvni tahrirlang, `verification_status` va
  `approval_status` ni yangilang, `DataConflict.resolution` ni yozing.
- Tarixiy nom, sana yoki shaxs bo'yicha shubha bo'lsa, yozuvni ommaviy
  qilmang; `draft` yoki `needs_verification` holatida qoldiring.

## 7. Ma'lum cheklovlar

- 1986–1987 direktor oralig'i manbada yo'q.
- 2026-yil holatiga ko'ra amaldagi direktor va xalqaro hamkorlik holati
  tasdiqlanmagan.
- Manbada o'quvchilar soni yoki o'qituvchilar soni keltirilmagan. Aloqa uchun
  manzil va ijtimoiy tarmoq sahifalari maktab tomonidan taqdim etilgan.
- «Taxminan 70 ming bitiruvchi» — manbadagi taxminiy raqam, aniq statistika
  emas.

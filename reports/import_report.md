# Import hisoboti

**Sana:** 2026-11-28  
**Buyruq:** `python manage.py seed_authentic`  
**Manba:** `doc_a`, `doc_b` (Word). `attestation_xlsx` admin tomonidan manba ro‘yxatidan olib tashlangan; asl fayl `private_sources/originals/` da saqlanadi.

## Manba hujjatlari

| Kalit | Fayl | Hajm | Paragraf | Tasvir | SHA-256 (qisqa) |
|---|---|---:|---:|---:|---|
| `doc_a` | `Mening maktabim  to'liq  varianti (2).docx` | 260 791 470 bayt | 2 865 | 777 | `d82141a0…` |
| `doc_b` | `Mening maktabim  to'liq  varianti.docx` | 260 792 983 bayt | 2 831 | 777 | `2b5f2092…` |

`doc_b` import uchun asosiy matn manbasi. `doc_a` bilan farq asosan bo'sh
paragraflar va formatlashda; mazmuniy ziddiyat aniqlanmadi.

## Yaratilgan yozuvlar

| Model | Soni |
|---|---:|
| `SourceDocument` | 2 |
| `MediaAsset` (ommaviy) | 35 |
| `DatabaseFile` (bazadagi fayl) | 37 |
| `ImageReview` | 0 |
| `SchoolFact` | 8 |
| `EducationalDirection` | 8 |
| `HistoricalPeriod` | 5 |
| `HistoricalEvent` | 25 |
| `LeadershipProfile` | 10 |
| `TeacherProfile` | 13 |
| `Partnership` | 7 |
| `InternationalProject` | 5 |
| `Achievement` | 12 |
| `GalleryAlbum` | 6 |
| `GalleryImage` | 17 |
| `ArchiveDocument` | 5 |
| `Event` (tarixiy) | 6 |
| `GraduateProfile` (qoralama) | 8 |
| `SourceReference` | 134 |
| `ImportedRecord` | 134 |
| `DataConflict` | 6 |

## Maxfiylik qarorlari

- **15 ta tasvir** ommaviy: bino, darvoza, nom lavhasi, kutubxona, sinfxona,
  akt zal, sport maydoni, koridor, Beethoven-Gymnasium fasadi, SPICE
  sertifikatlari, Inda-Gymnasium taqdimoti va xotira kitobi tasviri.
- **0 ta tasvir** `ImageReview` da qoldi; 777 ta nomzod yozuvi o‘chirildi.
  Saytda faqat `MediaAsset` ga bog‘langan va ommaviy belgilangan rasmlar
  ko‘rinadi; `private_sources/extracted/images/` dagi asl fayllar saqlangan.
- **8 ta bitiruvchi profili** `draft` holatida; ommaviy sahifaga chiqmaydi.
- **Attestatsiya Excel** manba ro‘yxatidan olib tashlandi; asl fayl
  `private_sources/originals/` da saqlanadi. 38 qator pedagog ma’lumoti ommaviy
  nashr etilmagan.
- O'quvchilarning ismlari `Achievement.participants_private` da; ommaviy
  sahifalarda umumiy tavsif ishlatilgan.
- Aloqa ma'lumotlari maktab tomonidan taqdim etilgan: manzil, Instagram va
  Telegram. Telefon va email ommaviy ko'rsatilmaydi.

## Ochiq ziddiyatlar

1. **1986–1987 direktor oralig'i** — Oqilova 1985–1986, Ibragimov 1987–1997;
   oraliq rahbar manbada yo'q. Holat: `open`.
2. **2026-yil holati** — Radjabova Z. I. 2004-yildan beri direktor, ammo
   2026-yildagi amaldaligi tasdiqlanmagan. `is_current=False`. Holat: `review`.
3. **Tasvirlar nashri** — manba kitobida chop etilgan, sayt uchun alohida
   rozilik yo'q. Faqat shaxssiz tasvirlar nashr etildi. Holat: `open`.

Hal qilingan / ziddiyat emas: maktab nomi o'zgarishi, Word nusxalari
paragraf soni va hajmi, Excel maxfiyligi.

## Ommaviy navigatsiya

Ommaviy menyudan **Bitiruvchilar**, **Ommaviy hujjatlar** va **Manbalar /
Manba. Paragraf. Tekshiruv** sahifalari olib tashlandi. Ular endi 404
qaytaradi; ma'lumotlar admin va boshqaruv panelida saqlanadi. Til
almashtirgichi har bir ommaviy sahifa va boshqaruv paneli menyusining o'ng
tomonida, oq/qora mavzu tugmasi yonida turadi; Django admin sarlavhasida ham
alohida joy bor. Interfeys o'zbek, rus, ingliz va nemis tillarida; tarixiy
matnlar va bazadagi tahririy kontent asl manba tilida.

**E'lonlar** sahifasi `/elonlar/` manzilida qo'shildi. E'lonlar
`Announcement` modelida saqlanadi, Django admin va boshqaruv panelida
yaratiladi/tahrirlanadi. Toifa, muhimlik belgisi, aniq vaqtgacha amal qilish
muddati va ixtiyoriy tashqi havola mavjud. Ommaviy sahifada faqat nashr
qilingan, tekshirilgan va ruxsat berilgan hamda muddati o'tmagan e'lonlar
ko'rinadi. Toifalar dashboardda boshqariladi; muddati o'tgan e'lonlar
`archive_expired_announcements` buyrug'i yoki dashboardga kirilganda avtomatik
arxivlanadi.

Qo'shimcha ravishda tadbirlar kalendari va ICS eksporti, qidiruv statistikasi,
statistika eksporti, JSON-LD/Open Graph/hreflang, WebP rasm variantlari,
PWA/offline rejim va faol qurilmalar boshqaruvi qo'shildi. Barcha asosiy
kontent toifalari uchun yagona markaz `/dashboard/toifalar/` qo'shildi:
e'lon, yangilik, tadbir, yutuq va teglarni bir joydan ko'rish, tahrirlash va
yangi toifa qo'shish mumkin.

## Baza va foydalanuvchilar

Asosiy baza — **Neon PostgreSQL** (`DATABASE_URL` `.env` ichida). Tez lokal
ishlash uchun `config.settings.local` SQLite’dan foydalanadi; testlar ham lokal
SQLite’da ishlaydi. Neon IPv6 marshruti ishlamaydigan tarmoqlarda `.env` dagi
`DATABASE_HOSTADDR` orqali tekshirilgan IPv4 manzil beriladi. Ro‘yxatdan
o‘tishda email, ism, familiya, nikname va parol saqlanadi; parol Django
tomonidan xeshlanadi. Kirish email yoki nikname bilan amalga oshiriladi.

Google OAuth 2.0 `django-allauth` orqali ulangan. Login va ro‘yxatdan o‘tish
sahifalarida Google tugmasi bor; u faqat `.env` dagi `GOOGLE_CLIENT_ID` va
`GOOGLE_CLIENT_SECRET` to‘ldirilganda ko‘rinadi. Google’dan ism, familiya va
tasdiqlangan email olinadi. Yangi Google foydalanuvchisi oddiy foydalanuvchi
bo‘ladi. Google’dan olingan tasdiqlangan email mavjud akkaunt emailiga mos
kelsa, Google akkaunt o‘sha hisobga avtomatik ulanadi va foydalanuvchi
parolsiz kiradi. Profil sahifasida qo‘lda ulash talab qilinmaydi. Tasdiqlanmagan
email yoki bir emailga mos keladigan bir nechta akkaunt bo‘lsa, avtomatik
ulash xavfsizlik uchun bloklanadi. Production callback manzili:
`https://4-school.uz/accounts/google/login/callback/`. CSP
`form-action` Google OAuth sahifasiga yo‘naltirishga ruxsat beradi; bu ruxsat
faqat Google kalitlari sozlanganida qo‘shiladi. Aks holda Chrome formani
bloklab, tugma bosilganda hech narsa sodir bo‘lmagandek ko‘rinadi.

Google branding verifikatsiyasi uchun ikkita ommaviy huquqiy sahifa qo‘shildi:
`/privacy/` va `/terms/`. Ular autentifikatsiyasiz va cookie talab qilmasdan
HTTP 200 qaytaradi; Googlebot uchun ham ochiq. Eski `/maxfiylik/` va
`/shartlar/` manzillari 301 bilan yangi sahifalarga yo‘naltiriladi. Maxfiylik
siyosatida Google orqali kirishda olinadigan ism, familiya, email va akkaunt
identifikatori, ulardan foydalanish maqsadi, tasdiqlangan email bo‘yicha
avtomatik ulanish siyosati hamda akkauntni o‘chirish tartibi bayon etilgan.

## Admin panel va huquqlar

Sayt menyusidagi **Admin** havolasi faqat `is_staff=True` foydalanuvchilarga
ko‘rinadi. Ro‘yxatdan o‘tgan har bir foydalanuvchi avtomatik **Foydalanuvchi**
bo‘ladi. `/dashboard/foydalanuvchilar/` sahifasida admin uni **Administrator**
qilib belgilaydi; o‘z huquqini o‘zgartirish bloklangan. Admin panelda rahbarlar,
ustozlar, yutuqlar, yangiliklar, tadbirlar, galereya (albom va suratlar) hamda
kutubxona nashrlari uchun to‘liq CRUD (qo‘shish, tahrirlash, o‘chirish) mavjud.
Saqlangan yozuv darhol tekshirilgan va nashrga ruxsat berilgan deb belgilanadi.
Rasm yuklanganda `MediaAsset` yozuvi va rasmning o‘zi `DatabaseFile` (Neon
`bytea`) ichida saqlanadi. Qo‘lda kiritilgan yozuvlarda `source_note` va
`AuditLog` yozuvi saqlanadi; import qilingan ma’lumotlar `SourceReference`
orqali asl hujjatga bog‘langan.

Sayt logotipi `SiteSettings.logo` maydonida; standart logo
`static/img/site-logo.jpg` (GitHub nusxasida ham mavjud). Admin yangi logo
yuklasa, `MediaAsset` fayli ishlatiladi.

Admin foydalanuvchilar sahifasida har bir foydalanuvchi uchun **Yangi parol**
tugmasi bor. U vaqtinchalik parol yaratadi va bir marta ko‘rsatadi. Django
parollarni bir tomonlama xesh bilan saqlaydi, shuning uchun eski parolni ko‘rish
mumkin emas. Login sahifasidagi **Parolni unutdingizmi?** havolasi email orqali
tiklash formasini ochadi; foydalanuvchi emailiga bir martalik havola yuboriladi.
Xat sayt brendiga mos HTML ko‘rinishida, logotip inline `cid:` rasmi bilan va
matnli zaxira nusxasi bilan yuboriladi. Email yetib kelmasa, administrator
manzili: `virusdev.uz@gmail.com`. Email yuborilishi uchun `.env` dagi
`EMAIL_URL` SMTP manziliga sozlangan bo‘lishi kerak; lokalda `console://`
havolani terminalga chiqaradi.

## Foydalanuvchi profili

Tizimga kirgandan keyin headerdagi **Kirish** tugmasi o‘rnida avatar
ko‘rsatiladi. Avatar orqali `/accounts/profil/` sahifasiga o‘tiladi. Har bir
foydalanuvchi ism, familiya, email, tug‘ilgan yili, jinsi, kasbi, yashash
manzili, o‘zi haqida ma’lumot va avatarni tahrirlaydi. Ma’lumotlar
`UserProfile` modelida foydalanuvchiga bog‘langan holda Neon bazasida saqlanadi.
Avatar ham `DatabaseFile` ichida Neon bazasida saqlanadi, uni faqat egasi va
admin ko‘ra oladi. Admin foydalanuvchilarning avatarining pastida
`static/img/admin-badge.png` belgisi ko‘rinadi.

## Bog‘lanish formasi

Forma faqat tizimga kirgan foydalanuvchilarga ko‘rinadi. Anonim foydalanuvchi
yuborishga urinsa, kirish sahifasiga yo‘naltiriladi va «Murojaat yuborish uchun
tizimga kiring yoki ro‘yxatdan o‘ting» xabari ko‘rsatiladi. Murojaatlar
`ContactMessage` modelida `user` bog‘lanishi bilan Neon bazasiga saqlanadi va
admin panelning **Murojaat formasi** bo‘limida to‘liq o‘qiladi.

## Tekshiruv

```text
python manage.py check
System check identified no issues (0 silenced).

python manage.py test tests
Ran 108 tests - OK
```

Testlar workflow, ustoz holati, seed natijalari, manba havolalari, maxfiylik,
qidiruv, til almashtirgichi va dashboard tarjimasi, Google OAuth tugmasi va callback manzili, Google’ni tasdiqlangan email bo‘yicha avtomatik ulash, email to‘qnashuvi xavfsizligi, ochiq maxfiylik va foydalanish shartlari sahifalari, E'lonlar sahifasi, toifalari va muddati, yagona toifalar markazi, tadbirlar kalendari/ICS, statistik eksport, WebP rasmlar, PWA/offline, sessiyalar boshqaruvi, dashboard ruxsati, admin CRUD, foydalanuvchi huquqlari, profil va
avatar, admin belgisi, sitemap/robots/favicon, bazadagi media saqlash,
parol tiklash, brendlangan HTML email va inline logotip, parol kuchi indikatori, bog'lanish formasi
autentifikatsiyasi, fayl traversal, ro‘yxatdan o‘tish va email/nikname bilan
kirishni qamrab oladi.

Qo‘shimcha tekshiruvlar:

- `python manage.py migrate` — `announcements.0001_initial`,
  `announcements.0002_alter_announcement_expires_at`,
  `analytics.0002_pageviewreferrer` va `accounts.0004_usersession` qo‘llanildi;
  mavjud yozuvlar o‘chirilmadi.
- 180 ta ommaviy URL crawler orqali tekshirildi — 0 ta kutilmagan 404/500.
- `collectstatic` production sozlamalarida 188 faylni yig‘di — xatosiz.
- Lighthouse: 12 ta ommaviy sahifada Accessibility **1.00**, Best Practices
  **1.00**, SEO **1.00**.
- `manage.py check --deploy` — xatosiz.
- Favicon `/favicon.ico` → `/static/img/favicon.svg` (301).
- Sitemap faqat ommaviy sahifalarni beradi; dashboard, admin va o‘chirilgan
  bo‘limlar yo‘q.

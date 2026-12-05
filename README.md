# Buxoro shahridagi 4-son umumta'lim maktabi — raqamli platforma

Manba, paragraf va tekshiruvga tayangan maktab platformasi. Sayt 1954–1955
o'quv yilidan bugunga qadar maktab tarixi, ustozlari, xalqaro hamkorligi va
tasdiqlangan natijalarini taqdim etadi.

## Texnologiyalar

- **Backend:** Django 5.2+ (loyihada Django 6.1.3), PostgreSQL (Neon), SQLite (lokal ishlash va testlar)
- **Ma'lumot:** Django ORM, migrationlar, `django-filter`
- **Hujjatlar:** `python-docx`, `openpyxl`, Pillow
- **Frontend:** Django templates, Tailwind CSS, Alpine.js, HTMX, GSAP, Lucide, Swiper
- **Shriftlar va vendor:** Fontsource + lokal `static/vendor/` (CDN talab qilinmaydi)
- **Server:** WhiteNoise, Gunicorn, Nginx (production)

## Admin panel va foydalanuvchilar

Saytda ro‘yxatdan o‘tgan har bir foydalanuvchi avtomatik **Foydalanuvchi**
huquqi bilan boshlanadi. Administrator huquqini berish uchun
`/dashboard/foydalanuvchilar/` sahifasida foydalanuvchini **Administrator** qilib
belgilang. Admin huquqi berilgan foydalanuvchilargina sayt menyusidagi
**Admin** havolasini ko‘radi va `/dashboard/` bo‘limiga kira oladi.

Admin panelda quyidagi bo‘limlar to‘liq tahrirlanadi (qo‘shish, o‘zgartirish,
o‘chirish):

- rahbarlar, ustozlar, yutuqlar;
- yangiliklar, tadbirlar;
- galereya albomlari va albom suratlari;
- kutubxona nashrlari.

Rasm yuklanganda `MediaAsset` yozuvi va rasmning o‘zi Neon bazasidagi
`DatabaseFile` (`bytea`) jadvalida saqlanadi. Shuning uchun saytni boshqa
serverga ko‘chirishda alohida `media/` papkasi shart emas — faqat baza
ulanishi yetarli. Saytda faqat tasdiqlangan va ommaviy belgilangan media
ko‘rinadi. Admin panelda saqlangan yangi yozuv darhol tekshirilgan va nashrga
ruxsat berilgan deb belgilanadi.

Standart sayt logotipi `static/img/site-logo.jpg`; uni `SiteSettings.logo`
maydoni orqali yangi rasm bilan almashtirish mumkin. Logo fayli statik bo‘lgani
uchun GitHub’dan klonlangan nusxada ham darhol ko‘rinadi.

Admin yuklagan rasmlar, avatarlar va hujjatlar endi bazada saqlanadi. `media/`
papkasi faqat eski import qilingan fayllar va zaxira uchun qoladi; u gitga
qo‘shilmaydi. Standart logo `static/` ichida bo‘lgani uchun u har doim mavjud.
Maxfiy `private_sources/` va `private_media/` papkalari bazaga yuborilmaydi.

Bog‘lanish formasini faqat tizimga kirgan foydalanuvchilar yubora oladi.
Murojaatlar Neon bazasida saqlanadi va admin panelning **Murojaat formasi**
bo‘limida to‘liq o‘qiladi.

## Foydalanuvchi profili

Tizimga kirgandan so‘ng headerdagi **Kirish** tugmasi o‘rnida foydalanuvchi
avatari ko‘rinadi. Avatar bosilganda `/accounts/profil/` sahifasi ochiladi.
Foydalanuvchi o‘z ismi, familiyasi, emaili, tug‘ilgan yili, jinsi, kasbi,
yashash manzili, o‘zi haqida ma’lumoti va avatarini tahrirlay oladi. Bu
ma’lumotlar `UserProfile` modelida har bir foydalanuvchiga bog‘langan holda
Neon bazasida saqlanadi.

Avatar ham `DatabaseFile` ichida Neon bazasida saqlanadi va faqat egasi hamda
admin tomonidan ko‘riladi. Admin foydalanuvchilarning avatarining pastida
`static/img/admin-badge.png` belgisi ko‘rsatiladi.

## Baza (Neon PostgreSQL)

Loyiha `.env` faylidagi `DATABASE_URL` orqali Neon PostgreSQL’ga ulanadi.

Admin yuklagan rasmlar, avatarlar, logotiplar va hujjatlar Neon bazasida saqlanadi.

Neon uzoq serverda joylashgani uchun birinchi ulanish sekin bo‘lishi mumkin.
Agar tarmoqda Neon’ning IPv6 manzillari ishlamasa, `.env` fayliga tekshirilgan
IPv4 manzilni qo‘shing.

### Import natijasi (joriy baza)

| Ko'rsatkich | Soni |
|---|---:|
| Ta'lim yo'nalishlari | 8 |
| Tarixiy davrlar | 5 |
| Tarixiy voqealar | 25 |
| Rahbarlar | 10 |
| Ustozlar | 13 |
| Xalqaro hamkorlar | 7 |
| Xalqaro loyihalar | 5 |
| Yutuqlar | 12 |
| Galereya albomlari | 6 |
| Kutubxona nashrlari | 5 |
| Tarixiy tadbirlar | 6 |
| Manba havolalari | 134 |

## Ommaviy bo'limlar

Asosiy menyu: Bosh sahifa, Maktab, Tarix, Rahbariyat, Ustozlar, Yutuqlar,
Xalqaro hamkorlik, Yangiliklar, E'lonlar, Tadbirlar, Galereya, Kutubxona,
Bog'lanish. Qidiruv butun sayt bo'ylab ishlaydi.

**E'lonlar** bo'limi `/elonlar/` manzilida. E'lonlar bazada `Announcement`
modelida saqlanadi; Django admin va boshqaruv panelining **Kontent** bo'limida
qo'shiladi, tahrirlanadi va o'chiriladi. Har bir e'lon toifasi, muhimlik
belgisi, aniq vaqtgacha amal qilish muddati va ixtiyoriy tashqi havolaga ega.
Nashr qilingan, tekshirilgan va ruxsat berilgan e'lonlargina ommaviy sahifada
ko'rinadi; muddati o'tgan e'lonlar avtomatik yashiriladi. Toifalarni dashboard
orqali boshqarish mumkin: `/dashboard/elon-toifalari/`. Barcha asosiy kontent
toifalari uchun yagona markaz: `/dashboard/toifalar/` — e’lon, yangilik,
tadbir, yutuq va teglarni bir joydan ko‘rish, tahrirlash yoki yangi toifa
qo‘shish mumkin. Galereya, kutubxona va hujjat toifalari tizim toifalari
sifatida shu sahifada ko‘rsatiladi.

Muddati o'tgan e'lonlarni kunlik arxivlash uchun cron:

```cron
0 0 * * * cd /srv/bukhara-school-4 && .venv/bin/python manage.py archive_expired_announcements
```

Qo'shimcha yaxshilangan imkoniyatlar:

- `/tadbirlar/kalendar/` — oylik tadbirlar kalendari; `/tadbirlar/eksport.ics` —
  Google/Apple Calendar uchun ICS eksport.
- Qidiruvda tur va yil bo'yicha filtr, moslik tartibi, oddiy imlo xatolariga
  chidamli zaxira qidiruv va qidiruv statistikasi.
- Statistikada haftalik o'sish, tashqi manbalar, qidiruv so'rovlari va CSV
  eksport.
- `NewsArticle`, `Announcement` va `Event` sahifalarida schema.org JSON-LD,
  breadcrumb va Open Graph; `hreflang` uchun `?lang=xx` qo'llab-quvvatlanadi.
- Ommaviy rasmlar WebP variantlari, `srcset`, lazy-load va uzoq muddatli kesh
  bilan beriladi.
- `/offline/` va `/sw.js` orqali PWA/offline rejim; telefon ekraniga o'rnatish
  mumkin.
- Profilda **Faol qurilmalar** ro'yxati va boshqa qurilmalardan chiqish.

Bitiruvchilar, ommaviy hujjatlar va manbalar auditi ommaviy menyudan olib
tashlangan; ular faqat boshqaruv paneli va admin orqali yuritiladi. Bu
ma'lumotlar o'chirilmagan, lekin sayt tashrif buyuruvchisiga ko'rsatilmaydi.

Til almashtirgichi har bir ommaviy sahifa va boshqaruv paneli menyusining
o'ng tomonida, oq/qora mavzu tugmasi yonida turadi. Django admin sarlavhasida
ham alohida til tanlash joyi bor. Tanlangan til interfeysning barcha qismlariga
(menyu, sarlavhalar, tugmalar, breadcrumbs, bo'sh holatlar, admin panel)
qo'llanadi. Tarixiy matnlar, shaxs ismlari va bazadagi tahririy kontent asl
manba tilida saqlanadi.

## Foydalanuvchilar

- Ro'yxatdan o'tish: email, ism, familiya, nikname va parol.
- Kirish: email **yoki** nikname + parol.
- Akkaunt topilmasa: “Bunday akkaunt yo'q. Iltimos, ro'yxatdan o'ting.”
- Parol xato bo'lsa: “Parol noto'g'ri. Qayta urinib ko'ring.”
- Oddiy foydalanuvchi bosh sahifaga, staff foydalanuvchi dashboardga yo'naltiriladi.
- Parollar Django tomonidan xeshlangan holda saqlanadi.
- Ro‘yxatdan o‘tishda parol maydoni fokuslanganda 3 bosqichli xavfsizlik indikatori va talablar ro‘yxati ko‘rsatiladi; maydondan chiqilganda panel yig‘iladi. Bajarilgan talablar yashil ✓ bilan belgilanadi.
- **Parolni unutish:** login ostidagi havola orqali emailga bir martalik tiklash havolasi yuboriladi. Email yetib kelmasa, administrator: `virusdev.uz@gmail.com`.
- Tiklash xati sayt brendiga mos HTML ko‘rinishida (loyiha logotipi inline `cid:` rasmi bilan), matnli zaxira nusxasi bilan yuboriladi. Havola bir marta ishlaydi.
- Parol tiklash emaili uchun `.env` da `EMAIL_URL=smtp://...` sozlangan bo‘lishi kerak. Lokalda `console://` havolani terminalga chiqaradi.

## Google OAuth 2.0

Google orqali kirish `django-allauth` orqali ishlaydi. Login va ro‘yxatdan
o‘tish sahifalarida Google logotipi bilan **“Google orqali davom etish”**
tugmasi ko‘rinadi. Tugma faqat quyidagi ikki qiymat `.env` da to‘ldirilganda
ko‘rsatiladi:

```env
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret
```

Google Cloud Console’dagi Web application OAuth client uchun:

- **Authorized JavaScript origins:** `https://4-school.uz`
- **Authorized redirect URIs:** `https://4-school.uz/accounts/google/login/callback/`

Production `.env` da qo‘shimcha ravishda:

```env
SITE_URL=https://4-school.uz
ALLOWED_HOSTS=4-school.uz,www.4-school.uz
CSRF_TRUSTED_ORIGINS=https://4-school.uz,https://www.4-school.uz
```

Muhim qoidalar:

- Google’dan kelgan ism, familiya va tasdiqlangan email saqlanadi.
- Yangi Google foydalanuvchisi oddiy **Foydalanuvchi** bo‘ladi; administrator
  yoki o‘qituvchi huquqi avtomatik berilmaydi.
- Google’dan olingan tasdiqlangan email mavjud akkaunt emailiga mos kelsa,
  Google akkaunt o‘sha hisobga **avtomatik ulanadi** va foydalanuvchi parolsiz
  kiradi. Profil sahifasida qo‘lda ulash talab qilinmaydi.
- Google emaili tasdiqlanmagan bo‘lsa yoki bitta emailga bir nechta akkaunt
  mos kelsa, xavfsizlik uchun avtomatik ulash bloklanadi.
- Google akkauntga berilgan ruxsatni Google hisobingiz sozlamalarida bekor
  qilish mumkin; akkauntni o‘chirish uchun bog‘lanish sahifasidan murojaat
  qilinadi.
- **Xavfsizlik eslatmasi:** saytda lokal email tasdiqlash o‘chirilgan
  (`ACCOUNT_EMAIL_VERIFICATION="none"`). Shu sabab avtomatik ulash
  Google’ning tasdiqlangan emailiga tayanadi; admin/staff akkauntlar uchun
  qo‘shimcha himoya (masalan, email tasdiqlash) tavsiya etiladi.
- Client Secret faqat `.env` da saqlanadi; `.gitignore` `.env` va `.env.*`
  fayllarini istisno qiladi. Secret’ni kodga yoki GitHub’ga yozmang.
- Migratsiyadan keyin `django.contrib.sites` yozuvi `SITE_URL` asosida
  yangilanadi. Productionda avval `python manage.py migrate` ishlating.
- CSP `form-action` Google’ning OAuth sahifasiga yo‘naltirishga ruxsat beradi
  (`https://accounts.google.com`). Bu ruxsat faqat Google kalitlari
  sozlanganida qo‘shiladi; aks holda forma faqat saytning o‘ziga yuboriladi.
- Google OAuth branding verifikatsiyasi uchun ochiq huquqiy sahifalar:
  `https://4-school.uz/privacy/` va `https://4-school.uz/terms/`. Ular
  autentifikatsiyasiz, cookie talab qilmasdan ochiladi; eski `/maxfiylik/`
  va `/shartlar/` manzillari 301 bilan yangi sahifalarga yo‘naltiriladi.

Lokal sinov uchun Google Cloud Console’da alohida OAuth client yarating va
redirect URI sifatida `http://127.0.0.1:8000/accounts/google/login/callback/`
qo‘shing; `.env` dagi `SITE_URL` ham shu manzilga mos bo‘lsin.

## Aloqa

- **Manzil:** Улица Низомий, 1, Bukhara, Узбекистан — <https://maps.app.goo.gl/G1kdgYHMTkZwdRJZA>
- **Instagram:** <https://www.instagram.com/buxoroshahar_4_maktab/reels/>
- **Telegram:** <https://t.me/navoiyschool>
- Telefon va email ommaviy ko'rsatilmaydi.

## Testlar

Joriy natija: **108 test OK**. Testlar nashr workflow'i, ustoz holati, seed
natijalari, manba havolalari, o'quvchi ismlarining ommaviy sahifalarda yo'qligi,
qidiruv, til almashtirgichi va dashboard tarjimasi, Google OAuth tugmasi va callback manzili, Google’ni tasdiqlangan email bo‘yicha avtomatik ulash, email to‘qnashuvi xavfsizligi, ochiq maxfiylik va foydalanish shartlari sahifalari, E'lonlar sahifasi, toifalari va muddati, yagona toifalar markazi, tadbirlar kalendari/ICS, statistik eksport, WebP rasmlar, PWA/offline, sessiyalar boshqaruvi, dashboard ruxsati, admin CRUD, foydalanuvchi huquqlari, parol
tiklash, brendlangan HTML email va inline logotip, parol kuchi indikatori, email havolasi, profil va avatar, admin belgisi,
sitemap/robots/favicon, bazadagi media saqlash, bog'lanish formasi
autentifikatsiyasi, maxfiy fayl yo'lidan chiqishning bloklanishi, ro'yxatdan
o'tish va email/nikname bilan kirishni qamrab oladi.

## Loyiha tuzilishi

```
apps/            Django ilovalari (core, school, history, leadership, teachers,
                 achievements, partnerships, news, announcements, gallery,
                 library, dashboard, ...)
config/          sozlamalar, URL va WSGI/ASGI
templates/       barcha ommaviy va dashboard shablonlari
static/          design system, vendor, shriftlar, Tailwind build
private_sources/ asl hujjatlar va chiqarilgan tasvirlar (gitga qo'shilmaydi)
reports/         manba tahlili, tasvir mappingi va hisobotlar
scripts/         setup/start, vendor nusxalash, manba tahlili
tests/           Django testlari
deploy/          Nginx, Gunicorn, systemd, Docker namunalari
```

## Litsenziya va manba

Sayt maktabning 70 yillik yubileyiga bag'ishlangan «Mening maktabim» xotira
kitobi asosida yaratilgan. Kitob muallifi va to'plovchisi — Xatamova Oliya
Sayfullayevna; muharrir — filologiya fanlari doktori Axmedova Shoira Nematovna.
Manba nashridan olingan matn va tasvirlar faqat maktab tarixini yoritish
maqsadida ishlatiladi. To'liq matn va maxfiy fayllar sayt orqali tarqatilmaydi.

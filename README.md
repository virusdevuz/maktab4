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

## Tez boshlash (Windows PowerShell)

```powershell
cd C:\Users\virus\Desktop\Bukhara-School-4
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
.\.venv\Scripts\python.exe manage.py createsuperuser
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
```

Sayt: <http://127.0.0.1:8000/> · Django admin: <http://127.0.0.1:8000/admin/> ·
Maktab admin paneli: <http://127.0.0.1:8000/dashboard/>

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

Loyiha `.env` faylidagi `DATABASE_URL` orqali Neon PostgreSQL’ga ulanadi:

```env
DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require
```

Neon bazasini tayyorlash:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_authentic
```

Admin yuklagan rasmlar, avatarlar, logotiplar va hujjatlar `DatabaseFile`
jadvalida `bytea` sifatida saqlanadi. Eski `media/` fayllarini bazaga ko‘chirish
uchun (idempotent):

```powershell
.\.venv\Scripts\python.exe manage.py import_media_to_db
```

`private_sources/` dagi 777 ta maxfiy surat nomzodi bazaga ko‘chirilmaydi;
ular `ImageReview` navbatida diskda qoladi.

Neon uzoq serverda joylashgani uchun birinchi ulanish sekin bo‘lishi mumkin.
Agar tarmoqda Neon’ning IPv6 manzillari ishlamasa, `.env` fayliga tekshirilgan
IPv4 manzilni qo‘shing:

```env
DATABASE_HOSTADDR=203.0.113.10
```

Tez lokal ishlash uchun SQLite rejimi (Neon’ga ulanmaydi):

```powershell
.\.venv\Scripts\python.exe manage.py runserver --settings=config.settings.local
```

`manage.py test` avtomatik lokal SQLite’ga o‘tadi, shuning uchun testlar Neon
bazasiga tegmaydi. Aniq test sozlamasi:

```powershell
.\.venv\Scripts\python.exe manage.py test tests --settings=config.settings.test
```

## Tez boshlash (Linux / macOS)

```bash
cd /path/to/Bukhara-School-4
bash scripts/setup.sh
source .venv/bin/activate
python manage.py createsuperuser
bash scripts/start.sh
```

## Qo'lda o'rnatish

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
npm install
npm run css:build
npm run vendor
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_authentic
python manage.py runserver
```

`.env` ichida `DATABASE_URL` bo‘lsa, sayt Neon bazasida ishlaydi; bo‘sh bo‘lsa,
lokal SQLite’ga tushadi. Ofisda internetsiz ishlash uchun
`--settings=config.settings.local` qo‘shing.

`npm run vendor` faqat `node_modules` qayta o'rnatilganda kerak. Tayyor vendor
fayllar `static/vendor/` ichida saqlanadi.

## Environment

`.env.example` dan `.env` yarating. Asosiy o'zgaruvchilar:

| O'zgaruvchi | Ma'nosi |
|---|---|
| `DEBUG` | Lokal uchun `True`; productionda `False` |
| `SECRET_KEY` | Productionda 50+ belgili tasodifiy qiymat |
| `ALLOWED_HOSTS` | Vergul bilan ajratilgan domenlar |
| `DATABASE_URL` | Neon PostgreSQL URL; bo'sh bo'lsa SQLite |
| `DATABASE_HOSTADDR` | Ixtiyoriy: Neon uchun tekshirilgan IPv4 manzil |
| `SITE_URL` | Kanonik sayt manzili |
| `EMAIL_URL` | `console://` yoki SMTP URL |
| `CSRF_TRUSTED_ORIGINS` | Production HTTPS domenlari |

Production sozlamalari: `config/settings/production.py`. Ular `SECRET_KEY` va
`ALLOWED_HOSTS` bo'lmasa ishga tushmaydi.

## Manba ma'lumotlari va import

Asl fayllar **o'zgartirilmagan** holda `private_sources/originals/` da:

- `Mening maktabim  to'liq  varianti (2).docx` — 260 791 470 bayt, 2865 paragraf
- `Mening maktabim  to'liq  varianti.docx` — 260 792 983 bayt, 2831 paragraf, SHA-256 `2b5f2092…a949`
- `Navbatdagi Majburiy Attestatsiya (1).xlsx` — 15 234 bayt, **maxfiy**

Import buyrug'i:

```bash
python manage.py seed_authentic --dry-run   # DB o'zgarishlarini sinab, bekor qiladi
python manage.py seed_authentic             # haqiqiy import
python manage.py seed_authentic --skip-images --skip-image-review  # tezkor sinov
```

Buyruq idempotent: yozuvlar `import_key` yoki tabiiy kalit bo'yicha yangilanadi.
Har bir muhim yozuv `SourceReference` orqali `doc_b` paragrafiga bog'lanadi.
`DataConflict` jadvalida 1986–1987 direktor oralig'i, 2026-yil holati, nom
o'zgarishi, hujjat variantlari va tasvir ruxsatlari qayd etilgan.

### Import natijasi (joriy baza)

| Ko'rsatkich | Soni |
|---|---:|
| Manba hujjatlari | 3 |
| Ommaviy media aktivlari | 15 |
| Bazadagi fayllar (`DatabaseFile`) | 15 |
| Surat tekshiruvi yozuvlari | 777 |
| Tasdiqlangan faktlar | 8 |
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
| Bitiruvchilar (qoralama, ommaviy emas) | 8 |
| Manba havolalari | 134 |
| Ma'lumot ziddiyatlari | 7 |

## Ommaviy bo'limlar

Asosiy menyu: Bosh sahifa, Maktab, Tarix, Rahbariyat, Ustozlar, Yutuqlar,
Xalqaro hamkorlik, Yangiliklar, Tadbirlar, Galereya, Kutubxona, Bog'lanish.
Qidiruv butun sayt bo'ylab ishlaydi.

Bitiruvchilar, ommaviy hujjatlar va manbalar auditi ommaviy menyudan olib
tashlangan; ular faqat boshqaruv paneli va admin orqali yuritiladi. Bu
ma'lumotlar o'chirilmagan, lekin sayt tashrif buyuruvchisiga ko'rsatilmaydi.

Til almashtirilganda interfeys (menyu, sarlavhalar, tugmalar, breadcrumbs,
bo'sh holatlar, asosiy ko'rsatkichlar) o'zbek, rus, ingliz va nemis tillarida
ko'rsatiladi. Tarixiy matnlar va shaxs ismlari asl manba tilida saqlanadi.

## Foydalanuvchilar

- Ro'yxatdan o'tish: email, ism, familiya, nikname va parol.
- Kirish: email **yoki** nikname + parol.
- Akkaunt topilmasa: “Bunday akkaunt yo'q. Iltimos, ro'yxatdan o'ting.”
- Parol xato bo'lsa: “Parol noto'g'ri. Qayta urinib ko'ring.”
- Oddiy foydalanuvchi bosh sahifaga, staff foydalanuvchi dashboardga yo'naltiriladi.
- Parollar Django tomonidan xeshlangan holda saqlanadi.

## Aloqa

- **Manzil:** Улица Низомий, 1, Bukhara, Узбекистан — <https://maps.app.goo.gl/G1kdgYHMTkZwdRJZA>
- **Instagram:** <https://www.instagram.com/buxoroshahar_4_maktab/reels/>
- **Telegram:** <https://t.me/navoiyschool>
- Telefon va email ommaviy ko'rsatilmaydi.

## Maxfiylik qoidalari

- O'quvchilarning ismlari, aniq ballari va attestatsiya natijalari ommaviy
  sahifalarda ko'rsatilmaydi. Ular faqat admin uchun maydonlarda saqlanadi.
- Maxfiy Excel ro'yxati `SourceDocument.confidentiality = "confidential"` va
  `ImportedRecord.outcome = "excluded"` bilan belgilangan.
- Faqat binolar, interyerlar va hujjat ko'rinishidagi tasvirlar ommaviy
  nashr etilgan. Shaxsli portretlar va guruh suratlari `ImageReview` navbatida.
- Maktab manzili va ijtimoiy tarmoq sahifalari maktab tomonidan taqdim etilgan.
  Telefon va email ommaviy ko'rsatilmaydi; ularning o'rniga Instagram va
  Telegram havolalari berilgan.
- `2026` holatiga ko'ra amaldagi direktor va hamkorlik holati alohida
  tasdiqlanishi kerak; `Radjabova Z. I.` uchun `is_current=False`.

## Testlar

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test tests --verbosity 2
```

Joriy natija: **49 test OK**. Testlar nashr workflow'i, ustoz holati, seed
natijalari, manba havolalari, o'quvchi ismlarining ommaviy sahifalarda yo'qligi,
qidiruv, til, dashboard ruxsati, admin CRUD, foydalanuvchi huquqlari, profil va
avatar, admin belgisi, sitemap/robots/favicon, bazadagi media saqlash,
bog'lanish formasi autentifikatsiyasi, maxfiy fayl yo'lidan chiqishning
bloklanishi, ro'yxatdan o'tish va email/nikname bilan kirishni qamrab oladi.

## Production deployment

`deploy/` ichida Nginx, Gunicorn, systemd va Docker namunalari bor. Eng qisqa
yo'l — Neon bazasi va Gunicorn:

```bash
export DJANGO_SETTINGS_MODULE=config.settings.production
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(64))')"
export ALLOWED_HOSTS='example.org,www.example.org'
export CSRF_TRUSTED_ORIGINS='https://example.org,https://www.example.org'
export SITE_URL='https://example.org'
export DATABASE_URL='postgresql://user:pass@host/neondb?sslmode=require'
# Agar Neon IPv6 marshruti ishlamasa:
export DATABASE_HOSTADDR='203.0.113.10'

python manage.py migrate
python manage.py collectstatic --noinput
python manage.py seed_authentic      # private_sources/ mavjud bo'lsa
gunicorn config.wsgi:application -c deploy/gunicorn.conf.py
```

Nginx `staticfiles/` ni beradi; bazadagi media `/db-media/` orqali Django
tomonidan beriladi (Nginx bu yo‘lni proxy qiladi). Avatarlar faqat
`/accounts/avatar/<id>/` himoyalangan ko‘rinishi orqali beriladi.
`private_sources/` va `private_media/` hech qachon ochiq katalog bo‘lmasligi
kerak.

Docker namunasi lokal PostgreSQL bilan ishlaydi:

```bash
docker compose up --build -d
```

`web` konteyneri ishga tushganda `migrate` va `collectstatic` avtomatik
bajariladi. Kontentni yuklash uchun `private_sources/` ni konteynerga mount
qiling va qo‘lda `seed_authentic` ishga tushiring.

Neon bilan Docker ishlatilsa, `.env` ichida `DATABASE_URL` ni Neon manziliga
qo‘ying — compose shu qiymatni ishlatadi. Aks holda Docker o‘rniga yuqoridagi
Gunicorn yo‘lidan foydalaning.

## Loyiha tuzilishi

```
apps/            Django ilovalari (core, school, history, leadership, teachers,
                 achievements, partnerships, gallery, library, dashboard, ...)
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

# Buxoro 4-maktab — 15 slaydli taqdimot

## Gamma uchun tayyor prompt

Quyidagi matnni Gamma’ga (Create with AI → Paste text / Outline) tashlang:

> 15 slaydli professional taqdimot yarat. Mavzu: «Buxoro shahridagi 4-son umumta’lim maktabi — raqamli platforma». Uslub: premium editorial, jade yashil (#0f5c4d), sand oltin (#c9a227), ink (#0b1514) va oq fon. Sarlavhalar uchun Cormorant Garamond, matn uchun Manrope. Har slaydda 3–5 ta qisqa bullet, katta raqamlar va minimal matn bo‘lsin. Rasmlar: maktab binosi, tarixiy fotoarxiv, o‘quvchilar va admin panel skrinshotlari. Slaydlar ketma-ketligi quyidagicha: muqova, muammo, yechim, loyiha haqida, arxitektura, texnologiyalar, ommaviy sayt, tarix va meros, kontent va galereya, admin panel, foydalanuvchi tizimi, maxfiylik va xavfsizlik, media bazada, natijalar, kelajak va demo.

---

## Slayd 1 — Muqova

**Buxoro shahridagi 4-son umumta’lim maktabi — raqamli platforma**

70 yillik tarix. Raqamli kelajak.

- 1954-yildan bugunga qadar
- Tarix, ta’lim va boshqaruv — bir platformada
- Neon PostgreSQL asosida

**Vizual:** maktab binosi va logo, jade-oltin gradient.
**Speaker note:** Bugungi taqdimotda maktab merosini zamonaviy raqamli platformaga qanday ko‘chirganimizni ko‘rsatamiz.

---

## Slayd 2 — Muammo

**Tarix tarqoq, ma’lumot ishonchsiz**

- 70 yillik materiallar Word, Excel va fotoarxivlarda
- Yagona xronologiya va yagona kirish nuqtasi yo‘q
- O‘quvchi ma’lumotlari va shaxsiy suratlar uchun maxfiylik xavfi
- Sayt yangilanishi uchun texnik bilim talab qilinadi

**Vizual:** tarqoq hujjatlar, papkalar va eski fotoarxiv kollaji.
**Speaker note:** Muammo shunchaki “sayt yo‘q” emas — ma’lumotning ishonchliligi va maxfiyligi ham.

---

## Slayd 3 — Yechim

**Yagona raqamli platforma**

- Ommaviy sayt: tarix, ustozlar, yutuqlar, galereya, kutubxona
- Admin panel: kontentni kod yozmasdan boshqarish
- Foydalanuvchi profili va rollar
- Manba, tekshiruv va nashr ruxsati bilan ishlash

**Vizual:** uch blokli diagramma — Sayt / Admin / Baza.
**Speaker note:** Platforma uch qatlamdan iborat: ko‘rish, boshqarish va ishonchli saqlash.

---

## Slayd 4 — Loyiha haqida

**Bir platforma — to‘rtta vazifa**

- Merosni saqlash: tarix va fotoarxiv
- Ta’limni taqdim etish: yo‘nalishlar va ustozlar
- Boshqaruv: admin panel va foydalanuvchilar
- Xavfsizlik: maxfiylik va ruxsatlar

**Raqamlar:** 12+ ommaviy bo‘lim · 4 til · 49 test · 180 URL audit.

**Vizual:** platforma bo‘limlari ikonkalari.
**Speaker note:** Har bir bo‘lim alohida modul, lekin yagona dizayn va yagona bazada.

---

## Slayd 5 — Arxitektura

**Qanday ishlaydi?**

- Brauzer → Nginx → Gunicorn → Django
- Ma’lumotlar: Neon PostgreSQL
- Rasmlar va fayllar: `DatabaseFile` (Neon `bytea`)
- Statik fayllar: WhiteNoise / Nginx
- Admin va foydalanuvchi sessiyalari: xavfsiz cookie va CSRF

**Vizual:** chapdan o‘ngga oqim diagrammasi.
**Speaker note:** Media fayllar ham bazada — yangi serverga ko‘chirishda alohida media papkasi shart emas.

---

## Slayd 6 — Texnologiyalar

**Zamonaviy va yengil stack**

- Backend: Django 6.1, Python 3.12+
- Baza: PostgreSQL (Neon)
- Frontend: Tailwind CSS, Alpine.js, HTMX, GSAP, Lucide, Swiper
- Server: Gunicorn, Nginx, WhiteNoise
- Test: Django test runner — 49 test

**Vizual:** texnologiya logotiplari, minimal.
**Speaker note:** Stack ochiq va standart — kelajakda yangi dasturchi tez qo‘shiladi.

---

## Slayd 7 — Ommaviy sayt

**Maktabning raqamli yuzi**

- Bosh sahifa, Maktab, Tarix, Rahbariyat, Ustozlar
- Yutuqlar, Xalqaro hamkorlik, Yangiliklar, Tadbirlar
- Galereya, Kutubxona, Bog‘lanish
- Qidiruv, tungi rejim, 4 til: uz / ru / en / de

**Vizual:** bosh sahifa va mobil ko‘rinish.
**Speaker note:** Sayt telefon, planshet va kompyuterda bir xil qulay ishlaydi.

---

## Slayd 8 — Tarix va meros

**1954-yildan bugunga qadar**

- 5 tarixiy davr
- 25 tarixiy voqea
- 10 rahbar profili
- 13 ustoz profili
- 134 manba havolasi

**Vizual:** vaqt chizig‘i va eski fotoarxiv.
**Speaker note:** Har bir muhim fakt asl hujjat, paragraf yoki jadval katakchasiga bog‘langan.

---

## Slayd 9 — Kontent va galereya

**Maktab hayoti bir joyda**

- 15 ta ommaviy media aktiv
- 6 galereya albomi
- 5 kutubxona nashri
- 6 tarixiy tadbir
- 12 yutuq · 7 hamkor · 5 xalqaro loyiha

**Vizual:** galereya mozaikasi va kutubxona muqovalari.
**Speaker note:** 777 ta manba tasviri alohida tekshirildi; ommaviy saytga 15 tasi tanlandi — faqat ruxsat berilganlari ommaga chiqadi.

---

## Slayd 10 — Admin panel

**Kontentni kod yozmasdan boshqarish**

- 7 bo‘lim: rahbarlar, ustozlar, yutuqlar, yangiliklar, tadbirlar, galereya, kutubxona
- Qo‘shish, tahrirlash, o‘chirish
- Rasm yuklash — avtomatik Neon bazasiga
- Foydalanuvchilar, murojaatlar, statistika, audit

**Vizual:** admin panel skrinshoti.
**Speaker note:** Admin panel oddiy o‘qituvchi va maktab rahbari uchun mo‘ljallangan.

---

## Slayd 11 — Foydalanuvchi tizimi

**Har bir foydalanuvchi — o‘z profili**

- Ro‘yxatdan o‘tish: email, ism, familiya, nikname
- Kirish: email **yoki** nikname + parol
- Profil: tug‘ilgan yil, jinsi, kasbi, manzil, bio, avatar
- Rollar: Foydalanuvchi / Administrator
- Admin avatarining pastida maxsus belgi

**Vizual:** profil sahifasi va avatar.
**Speaker note:** Oddiy foydalanuvchi o‘zini admin qila olmaydi — huquqni faqat admin beradi.

---

## Slayd 12 — Maxfiylik va xavfsizlik

**Ishonch — platformaning asosi**

- O‘quvchilarning ismi, ballari va shaxsiy ma’lumotlari ommaviy emas
- Maxfiy Excel va manba fayllari alohida saqlanadi
- Suratlar `ImageReview` navbatidan o‘tadi
- CSP, CSRF, autentifikatsiya va rol tekshiruvi
- Admin sahifalari faqat staff uchun

**Vizual:** qulf va maxfiylik qatlamlari.
**Speaker note:** Maxfiylik keyingi o‘zgarishlarda ham birinchi o‘rinda turadi.

---

## Slayd 13 — Media bazada

**Rasmlar endi Neon ichida**

- `DatabaseFile` jadvali — rasm binarysi `bytea` ko‘rinishida
- 15 ta ommaviy rasm bazaga ko‘chirildi
- Admin yuklagan har bir rasm avtomatik bazaga tushadi
- `/db-media/...` orqali xavfsiz beriladi
- Avatarlar faqat egasi va adminga ko‘rinadi

**Vizual:** baza → rasm → brauzer oqimi.
**Speaker note:** Yangi serverga ko‘chirishda media papkasini ko‘chirish shart emas — baza yetarli.

---

## Slayd 14 — Natijalar

**Platforma tayyor va tekshirilgan**

- 49 test — OK
- 180 ta ommaviy URL — 0 xatolik
- 183 statik fayl — `collectstatic` xatosiz
- `check --deploy` — xatosiz
- 4 til, mobil dizayn, SEO: sitemap / robots / favicon

**Vizual:** katta raqamlar va yashil check ikonkalari.
**Speaker note:** Bu natijalar sayt nafaqat chiroyli, balki barqaror ekanini ko‘rsatadi.

---

## Slayd 15 — Kelajak va demo

**Keyingi qadamlar**

- Yangiliklar va e’lonlarni muntazam yuritish
- O‘qituvchilar uchun alohida kabinet
- Mobil ilova yoki PWA
- Monitoring, zaxira nusxa va xavfsizlik auditlari

**Demo:** Bosh sahifa → Tarix → Ustozlar → Galereya → Admin panel → Profil.

**Yakuniy xabar:** *Merosni saqlaymiz, kelajakni birga quramiz.*

**Vizual:** maktab logo, QR-kod va “Rahmat” yozuvi.
**Speaker note:** Savollaringizni so‘rang; keyingi bosqichda kontentni to‘ldirish va foydalanuvchilarni jalb qilishga o‘tamiz.

---

## Dizayn bo‘yicha tavsiyalar

- **Ranglar:** jade `#0f5c4d`, sand `#c9a227`, ink `#0b1514`, oq `#fbfaf7`.
- **Shriftlar:** sarlavha — Cormorant Garamond; matn — Manrope.
- **Uslub:** katta bo‘sh joy, nozik chiziqlar, arxiv fotolari, oltin urg‘u.
- **Raqamlar:** 49, 180, 134, 777, 25, 13, 10 — har birini alohida katta raqam qilib ko‘rsating.
- **Matn:** har slaydda 3–5 bullet; qolgan tafsilotni speaker notes’ga yozing.

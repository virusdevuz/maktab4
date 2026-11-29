# Production deployment qo'llanmasi

## 1. Server tayyorlash

Ubuntu 24.04 LTS misolida:

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip nginx postgresql postgresql-contrib
sudo useradd --system --home /srv/bukhara-school-4 --shell /usr/sbin/nologin school4
sudo mkdir -p /srv/bukhara-school-4
sudo chown -R school4:www-data /srv/bukhara-school-4
```

Loyihani `/srv/bukhara-school-4` ga joylashtiring. `private_sources/` va
`private_media/` ni faqat serverdagi `school4` foydalanuvchisi o'qiy oladigan
qilib qo'ying:

```bash
chmod 700 /srv/bukhara-school-4/private_sources
chmod 700 /srv/bukhara-school-4/private_media
```

## 2. PostgreSQL

```sql
CREATE DATABASE school4;
CREATE USER school4 WITH ENCRYPTED PASSWORD 'strong-password';
GRANT ALL PRIVILEGES ON DATABASE school4 TO school4;
```

## 3. Environment

```bash
cp deploy/.env.production.example .env
nano .env
```

`SECRET_KEY` ni 50+ belgili tasodifiy qiymat qiling:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

`ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` va `SITE_URL` ni haqiqiy domenga
moslang. `DEBUG=False`.

## 4. O'rnatish

```bash
cd /srv/bukhara-school-4
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Tailwind CSS va vendor (agar static tayyor bo'lmasa)
npm install
npm run css:build
npm run vendor

export DJANGO_SETTINGS_MODULE=config.settings.production
python manage.py migrate
python manage.py seed_authentic
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

`seed_authentic` ni `private_sources/` mavjud bo'lgan serverda ishga tushiring.
Docker image ichida shaxsiy manbalar yo'q; importni hostda bajaring yoki
`private_sources/` ni read-only volume qilib ulang.

## 5. Gunicorn va systemd

```bash
sudo cp deploy/bukhara-school-4.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now bukhara-school-4
sudo systemctl status bukhara-school-4
```

Gunicorn `127.0.0.1:8001` da tinglaydi. Nginx upstream shu manzilga mos.

## 6. Nginx

```bash
sudo cp deploy/nginx.conf /etc/nginx/sites-available/school4
sudo ln -s /etc/nginx/sites-available/school4 /etc/nginx/sites-enabled/school4
sudo nginx -t
sudo systemctl reload nginx
```

HTTPS uchun Certbot:

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d school4.example.org -d www.school4.example.org
```

## 7. Docker variant

```bash
cp deploy/.env.production.example .env
# .env ichida SECRET_KEY, ALLOWED_HOSTS, POSTGRES_PASSWORD ni to'ldiring
docker compose up -d --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
```

Dockerda `seed_authentic` uchun manbalarni volume qilib ulang:

```yaml
volumes:
  - ./private_sources:/app/private_sources:ro
  - ./reports:/app/reports:ro
```

Keyin:

```bash
docker compose exec web python manage.py seed_authentic
```

## 8. Tekshiruv

```bash
curl -I https://school4.example.org/
curl -I https://school4.example.org/static/css/tailwind.css
curl -I https://school4.example.org/media/public/assets/...
curl -I https://school4.example.org/admin/
```

- `/private_sources/` va `/private_media/` 404 qaytarishi kerak.
- `manage.py check --deploy` ni production environment bilan ishga tushiring.
- `DEBUG=False`, `SECURE_SSL_REDIRECT=True`, HSTS yoqilganini tekshiring.

## 9. Zaxira nusxa

```bash
pg_dump -U school4 school4 > /backup/school4-$(date +%F).sql
tar -czf /backup/school4-media-$(date +%F).tar.gz /srv/bukhara-school-4/media
```

`private_sources/` ni alohida, shifrlangan zaxiraga oling. Uni hech qachon
`media/` yoki `static/` ichiga ko'chirmang.

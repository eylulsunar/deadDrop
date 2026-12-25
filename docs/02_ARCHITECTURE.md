# Sistem Mimarisi ve Tasarım - DeadDrop

## Sistem Mimarisi
```mermaid
graph LR
    Client[Tarayıcı / HTML-CSS-JS Arayüzü] -->|HTTPS / REST| API[FastAPI Backend]
    API -->|Fernet AES + PBKDF2-HMAC| Crypto[Crypto Servisi]
    API -->|SQLAlchemy / Sync| DB[(PostgreSQL / SQLite)]
```

## Bileşenler ve Veri Akışı
- **Web Arayüzü (`src/static/`):** Harici CDN veya build adımı gerektirmeyen sade HTML, CSS ve JavaScript dosyaları (`index.html`, `app.js`, `reveal.html`, `reveal.js`, `style.css`) doğrudan FastAPI tarafından sunulur.
- **API Katmanı (`src/main.py`):**
  - `GET /` ve `GET /s/{secret_id}`: Not oluşturma ve görüntüleme ekranları
  - `GET /health`: Veritabanı bağlantı kontrolü (`SELECT 1`) ve sağlık durumu
  - `GET /api/stats`: Toplam oluşturulan ve imha edilen not sayaçları
  - `POST /api/secrets`: Notu şifreleyip kaydeder (`201 Created`)
  - `GET /api/secrets/{secret_id}/status`: Süre ve kalan okunma hakkını kontrol eder (`200` / `410`)
  - `POST /api/secrets/{secret_id}/reveal`: Parola doğrulaması yapar, içeriği çözer, hakkı düşürür ve hak 0 olduğunda kaydı siler (`200` / `403` / `410`)
- **Kriptografi Servisi (`src/crypto.py`):** Not içeriği Fernet (`AES-128-CBC + HMAC`) ile şifrelenir; isteğe bağlı erişim parolaları PBKDF2-HMAC-SHA256 ile özetlenip doğrulanır.
- **Veri Katmanı (`src/database.py`):** Senkron SQLAlchemy (`SessionLocal`, `Session`) üzerinde `SecretNote`, `AccessLog` ve `SystemStat` modelleri kullanılır. PostgreSQL ortamında eşzamanlı okuma çakışmalarını önlemek için `SELECT ... FOR UPDATE` (`with_for_update()`) kilitlemesi uygulanır.

## Ortam ve Dağıtım Mimarisi
- **Yerel Geliştirme ve Test:** SQLite veritabanı (`tests/conftest.py` ile testlerde izole geçici dosya) ve `pytest` / `ruff` kontrolleri.
- **Konteyner ve CI/CD:** Python 3.11 tabanlı `Dockerfile` (root olmayan `appuser`, `/health` tabanlı `HEALTHCHECK`, dinamik `PORT`) ve GitHub Actions (`ci.yml`) üzerinde SHA-256 hash doğrulamalı `requirements.lock` ile kurulum.
- **Üretim Ortamı:** Render Web Service (Docker) + Render PostgreSQL; `DATABASE_URL` ve sabit `ENCRYPTION_KEY` ortam değişkenleri üzerinden yönetilir.

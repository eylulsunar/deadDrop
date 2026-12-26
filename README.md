# DeadDrop

## Proje Özeti
DeadDrop, parola, API anahtarı veya geçici metinleri oku-ve-imha-et (burn-after-reading) mantığıyla paylaşmaya yarayan bir web uygulamasıdır. Girilen notlar veritabanında Fernet (AES-128-CBC + HMAC) ile şifrelenerek saklanır; isteğe bağlı erişim parolaları PBKDF2-HMAC-SHA256 ile özetlenir ve okunma limiti dolduğunda kayıt silinir. Süresi dolan notlara erişim hemen kapanır. Uygulama bu kayıtları açılışta, ardından her 60 saniyede bir veya erişim sırasında siler.

## Canlı Erişim
- **Canlı Uygulama:** https://deaddrop-fti1.onrender.com
- **Health Check:** https://deaddrop-fti1.onrender.com/health
- **API Dokümantasyonu (Swagger):** https://deaddrop-fti1.onrender.com/docs
- **Demo Video (Liste Dışı):** https://youtu.be/9B_4DG6wwUg
  - `00:00` — Canlı ürün turu (Render Live, `/health`, TTL `410`, parolalı not oluşturma)
  - `01:02` — Çekirdek mantık ve hata senaryosu (`403` hatalı parola, `200` okuma, çoklu okuma ve `410` imha)
  - `01:58` — CI/CD ve YZ iş akışı (GitHub Actions, SonarCloud, AI günlüğü, `Dockerfile`, `requirements.lock`)

> **Not:** Uygulama Render ücretsiz planında çalıştığı için hareketsizlik sonrasında uyku moduna geçebilir; ilk isteğin yanıtlanması 50 saniye veya daha fazla sürebilir.

## Kurulum ve Çalıştırma

### Docker ile Çalıştırma
```bash
cp .env.example .env
# .env içindeki ENCRYPTION_KEY değerini geçerli bir Fernet anahtarı ile değiştirin:
# python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# Yerelde PostgreSQL kullanmayacaksanız DATABASE_URL satırını yorum (#) olarak bırakın (SQLite kullanılır).
docker build -t deaddrop .
docker run --rm -p 8000:8000 --env-file .env deaddrop
```
*(Depoda `docker-compose.yml` bulunmadığından konteyner doğrudan `Dockerfile` üzerinden derlenip çalıştırılır.)*

### Yerel Python Ortamı ile Çalıştırma
```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn src.main:app --reload
```
Uygulama `http://127.0.0.1:8000` adresinde, Swagger API dokümantasyonu `http://127.0.0.1:8000/docs` adresinde açılır.

### Test ve Lint
```bash
ruff check src/ tests/
pytest -v
```

## Temel Özellikler
- **Şifreli saklama:** Not metinleri sunucu tarafında Fernet (AES-128-CBC + HMAC) ile şifrelenir.
- **Okunma limiti (`max_views`) ve TTL (`ttl_minutes`):** Limit dolduğunda veya süre bittiğinde erişim kapanır (`410 Gone`).
- **İsteğe bağlı parola koruması:** Parolalar PBKDF2-HMAC-SHA256 ile özetlenir; hatalı parolada not tüketilmeden `403 Forbidden` döner.
- **Durum ve sağlık uçları:** `GET /health`, `GET /api/stats`, `POST /api/secrets` (`201`), `GET /api/secrets/{secret_id}/status`, `POST /api/secrets/{secret_id}/reveal`.
- **Sade web arayüzü:** Harici CDN veya build adımı gerektirmeyen HTML, CSS ve JavaScript sayfaları (`/` ve `/s/{secret_id}`).

## Teknoloji Yığını ve Güvenlik
- **Backend ve Veri:** Python 3.11+ (Docker/CI; yerel Windows Python 3.9 uyumluluğu `requirements.txt` ve `# noqa: UP017/UP045` ile korunmuştur), FastAPI, SQLAlchemy (senkron), PostgreSQL (Render üretim) / SQLite (yerel geliştirme ve test)
- **Test ve Lint:** `pytest` ve `ruff check src/ tests/`
- **CI/CD ve Analiz:** GitHub Actions (her PR ve `main` push'unda lint + test), SonarCloud (`Quality Gate passed`, Security ve Reliability `A`)
- **Konteyner Güvenliği:** `python:3.11-slim`, root olmayan `appuser`, `/health` tabanlı `HEALTHCHECK`, dinamik `PORT`, SHA-256 hash doğrulamalı `requirements.lock`

## Ortam Değişkenleri
Örnek şablon `.env.example` dosyasında yer alır. Gerçek `.env` dosyası `.gitignore` kapsamındadır ve depoya eklenmez.

| Değişken | Açıklama |
|---|---|
| `ENCRYPTION_KEY` | Geçerli Fernet anahtarı (tüm ortamlarda sabit tanımlanması zorunludur) |
| `DATABASE_URL` | PostgreSQL bağlantı adresi; yerelde yorum (`#`) olarak bırakıldığında SQLite kullanılır |

## Proje Yapısı
```text
.
├── .github/workflows/ci.yml   # GitHub Actions CI hattı
├── docs/
│   ├── 01_PRD.md              # Ürün gereksinim dokümanı
│   ├── 02_ARCHITECTURE.md     # Sistem mimarisi, ERD, API özeti ve ADR
│   ├── 03_AI_WORKFLOW.md      # YZ kullanım ve insan müdahalesi günlüğü
│   └── 04_TEST_REPORT.md      # Test stratejisi, komutlar, sonuçlar ve kısıtlar
├── src/
│   ├── static/                # Web arayüzü (index/reveal HTML, JS, CSS)
│   ├── config.py              # Ortam değişkeni ayarları
│   ├── crypto.py              # Fernet ve PBKDF2-HMAC-SHA256 işlemleri
│   ├── database.py            # SQLAlchemy modelleri ve oturum yönetimi
│   └── main.py                # FastAPI uygulaması ve API uçları
├── tests/
│   ├── conftest.py            # İzole SQLite test ortamı
│   ├── test_api.py            # API ve entegrasyon testleri (11 test)
│   └── test_crypto.py         # Kriptografi birim testleri (5 test)
├── AGENTS.md                  # YZ kodlama asistanı kuralları
├── Dockerfile                 # Üretime hazır konteyner tanımı
├── requirements.lock          # SHA-256 hash kilitli Linux Python 3.11 bağımlılıkları
├── requirements.txt           # Bağımlılık listesi
└── SUBMISSION.json            # Teslim meta verileri
```

## Dokümantasyon ve Bağlantılar
- [Ürün Gereksinim Dokümanı (PRD)](docs/01_PRD.md)
- [Sistem Mimarisi](docs/02_ARCHITECTURE.md)
- [Yapay Zeka Kullanım ve Hata Günlüğü](docs/03_AI_WORKFLOW.md)
- [Test Raporu](docs/04_TEST_REPORT.md)
- [YZ Kodlama Kuralları](AGENTS.md)
- [GitHub Actions Çalıştırmaları](https://github.com/eylulsunar/deadDrop/actions)

## Takım
- **Furkan Bayram Metin** (`242802023`) — GitHub: `@bayrammetin` — Backend, Frontend & Documentation
- **Eylül Sunar** (`242802060`) — GitHub: `@eylulsunar` — Backend, DevOps & QA

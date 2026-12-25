# Sistem Mimarisi ve Tasarım - DeadDrop

## Sistem Mimarisi
```mermaid
graph LR
    Client[Tarayıcı / HTML-CSS-JS Arayüzü] -->|HTTPS / REST| API[FastAPI Backend]
    API -->|Fernet AES + PBKDF2-HMAC| Crypto[Crypto Servisi]
    API -->|SQLAlchemy / Sync| DB[(PostgreSQL / SQLite)]
```

## Veritabanı Şeması (ERD)
Veri katmanı `src/database.py` içinde senkron SQLAlchemy modelleri (`SecretNote`, `AccessLog`, `SystemStat`) ile tanımlıdır.

```mermaid
erDiagram
    SECRETS {
        string id PK
        text encrypted_content
        string passphrase_hash "nullable"
        int remaining_views
        datetime expires_at
        datetime created_at
    }
    ACCESS_LOGS {
        int id PK
        string secret_id FK "ON DELETE SET NULL, nullable"
        string action
        int status_code
        datetime accessed_at
    }
    SYSTEM_STATS {
        int id PK
        int total_created
        int total_destroyed
    }
    SECRETS ||--o{ ACCESS_LOGS : "tracks"
```

## API Özeti
| Yöntem | Uç Nokta | Açıklama | HTTP Durum Kodları |
|---|---|---|---|
| `GET` | `/` | Not oluşturma web arayüzünü sunar | `200` |
| `GET` | `/s/{secret_id}` | Not görüntüleme web arayüzünü sunar | `200` |
| `GET` | `/health` | Veritabanı bağlantısını (`SELECT 1`) doğrulayıp `{"status":"ok","service":"deaddrop","timestamp":"..."}` döndürür | `200` |
| `GET` | `/api/stats` | Toplam oluşturulan ve imha edilen not sayaçlarını döndürür | `200` |
| `POST` | `/api/secrets` | Notu şifreler, `remaining_views` ve `expires_at` ile kaydeder | `201`, `422` |
| `GET` | `/api/secrets/{secret_id}/status` | Notun geçerlilik süresini ve kalan hakkını sorgular (süresi dolduysa siler) | `200`, `410` |
| `POST` | `/api/secrets/{secret_id}/reveal` | Parola doğrulaması yapar, içeriği çözer, hakkı düşürür ve hak 0 olduğunda siler | `200`, `403`, `410`, `422` |

## Mimari Kararlar (ADR)
- **ADR-1 — Uygulama Düzeyinde Şifreleme ve Parola Özetleme:** Not metinleri veritabanına yazılmadan önce Fernet (`AES-128-CBC + HMAC`) ile şifrelenir; isteğe bağlı erişim parolaları PBKDF2-HMAC-SHA256 ile özetlenip doğrulanır. Böylece veritabanı sızıntısında düz metin içerik veya parola açığa çıkmaz.
- **ADR-2 — Senkron SQLAlchemy ve Satır Kilitleme:** Veritabanı işlemleri senkron SQLAlchemy oturumlarıyla (`SessionLocal`) yönetilir; PostgreSQL üretim ortamında eşzamanlı okuma yarışlarını önlemek için `SELECT ... FOR UPDATE` (`with_for_update()`) kilitlemesi kullanılır. Yerel geliştirme ve `pytest` testleri SQLite üzerinde çalışır.
- **ADR-3 — Harici Build Adımı Olmayan Web Arayüzü:** Frontend (`src/static/`) sade HTML, CSS ve JavaScript olarak doğrudan FastAPI tarafından sunulur; harici CDN bağımlılığı ve ayrı frontend derleme süreci gerektirmez.
- **ADR-4 — Konteyner ve Tedarik Zinciri Sertleştirmesi:** `Dockerfile` Python 3.11 slim imajı üzerinde root olmayan `appuser`, `/health` tabanlı `HEALTHCHECK` ve dinamik `PORT` kullanır. Hem Docker hem de GitHub Actions CI, Linux Python 3.11 bağımlılıklarını SHA-256 hash doğrulamalı `requirements.lock` dosyasından (`--no-deps --only-binary :all: --require-hashes`) kurar.

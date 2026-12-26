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

### ADR-01: Uygulama Düzeyinde Fernet Şifreleme ve PBKDF2-HMAC-SHA256
- **Bağlam:** Hassas notların veritabanı sızıntısında dahi düz metin olarak açığa çıkmaması ve isteğe bağlı parolaların güvenle saklanması gerekiyordu.
- **Karar:** Not içeriği veritabanına yazılmadan önce Fernet (`AES-128-CBC + HMAC`) ile şifrelenir; isteğe bağlı erişim parolaları PBKDF2-HMAC-SHA256 ile özetlenerek doğrulanır.
- **Gerekçe:** Simetrik kimlik doğrulamalı şifreleme (`InvalidToken` kontrolüyle kurcalanma tespiti) ve Python standart kütüphanesiyle güvenli parola özeti düşük bağımlılıkla güçlü koruma sağlar.

### ADR-02: Senkron SQLAlchemy ve PostgreSQL Satır Kilitleme
- **Bağlam:** Tek kullanımlık bir nota aynı anda iki istek geldiğinde yarış durumu (race condition) nedeniyle iki kez okunması engellenmeliydi; ayrıca yerel testler kurulum gerektirmeden SQLite'ta çalışmalıydı.
- **Karar:** Veri katmanı senkron SQLAlchemy oturumlarıyla (`SessionLocal`) kuruldu; okuma/imha işleminde `with_for_update()` satır kilitlemesi kullanılır.
- **Gerekçe:** Render üzerindeki PostgreSQL ortamında `SELECT ... FOR UPDATE` eşzamanlı okuma çakışmalarını engellerken yerel `pytest` koşuları geçici SQLite üzerinde ek servis gerektirmeden çalışır.

### ADR-03: Harici Build Adımı Olmayan Web Arayüzü
- **Bağlam:** MVP süresi içinde hem kolay dağıtılan hem de harici CDN riski taşımayan sade bir arayüz gerekiyordu.
- **Karar:** `src/static/` altındaki HTML, CSS ve JavaScript dosyaları ayrı bir frontend derleme aracı olmadan doğrudan FastAPI tarafından sunulur.
- **Gerekçe:** Tek bir konteyner ve tek bir CI hattı ile bakım maliyeti düşer ve canlı dağıtım süresi kısalır.

### ADR-04: Konteyner Sertleştirmesi ve Hash Kilitli Bağımlılıklar
- **Bağlam:** SonarCloud analizinde bağımlılıkların hash doğrulamasız kurulmasına dair `S8544` güvenlik uyarıları ortaya çıktı.
- **Karar:** `Dockerfile` Python 3.11 slim üzerinde root olmayan `appuser`, `/health` `HEALTHCHECK` ve dinamik `PORT` ile yapılandırıldı; hem Docker hem GitHub Actions CI, `requirements.lock` dosyasını `--no-deps --only-binary :all: --require-hashes` ile kurar.
- **Gerekçe:** Tedarik zinciri bütünlüğü istisna (`Accepted`) eklenmeden doğrudan teknik çözümle güvenceye alınır ve kalite kapısı `Quality Gate passed` durumuna gelir.

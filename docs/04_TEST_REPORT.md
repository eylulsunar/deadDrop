# Test Raporu - DeadDrop

## Test Ortamı
- **Tarih:** 24.12.2026
- **İşletim Sistemi / Python:** Windows (`win32`) / Python 3.9.1 (yerel), Python 3.11 (GitHub Actions CI)
- **Test Çatısı:** `pytest 8.4.2`, `anyio 4.12.1`, FastAPI `TestClient`
- **Veritabanı (Test):** Geçici SQLite veritabanı (`tests/conftest.py` ile izole edilmiştir)

## Özet Sonuçlar
- **Toplam Test:** 16 (`16 passed`, `0 failed`)
- **Toplam Süre:** 3.55s
- **API / Entegrasyon Testleri:** 11 passed
- **Kriptografi Birim Testleri:** 5 passed
- **Lint (Ruff):** `ruff check src/ tests/` doğrulaması (`UP017` ve `UP045` Python 3.9 uyumluluğu için ilgili satırlarda `# noqa` ile işaretlendi)

## Çalıştırılan Test Senaryoları

### API ve Entegrasyon Testleri (`tests/test_api.py`)
| Test Adı | Kapsam | Sonuç |
|---|---|---|
| `test_health_check` | `/health` uç noktası `200 OK` ve alan doğrulaması | PASSED |
| `test_frontend_pages_served` | `/` ve `/s/{secret_id}` HTML arayüz sunumu | PASSED |
| `test_create_secret_encrypts_content_in_db` | Not içeriğinin veritabanında düz metin saklanmaması | PASSED |
| `test_single_view_secret_reveal_and_destroy` | Tek kullanımlık notun okunma sonrası `410 Gone` olması | PASSED |
| `test_multi_view_secret_counts_down` | Çoklu okunma sayacının azalması ve sıfırda silinmesi | PASSED |
| `test_passphrase_protection_enforced` | Eksik/hatalı parolada `403`, doğru parolada `200` dönmesi | PASSED |
| `test_expired_secret_status_returns_410_and_deletes` | Süresi dolan notun durum sorgusunda silinmesi (`410`) | PASSED |
| `test_expired_secret_reveal_returns_410_and_deletes` | Süresi dolan notun okuma isteğinde silinmesi (`410`) | PASSED |
| `test_nonexistent_secret_returns_410` | Var olmayan notlarda `410 Gone` yanıtı | PASSED |
| `test_validation_rejects_invalid_payload` | Geçersiz içerik, `max_views` ve `ttl_minutes` için `422` | PASSED |
| `test_stats_tracks_created_and_destroyed` | Oluşturulan ve imha edilen not sayaçlarının güncellenmesi | PASSED |

### Kriptografi Birim Testleri (`tests/test_crypto.py`)
| Test Adı | Kapsam | Sonuç |
|---|---|---|
| `test_encrypt_and_decrypt_roundtrip` | Fernet şifreleme ve çözme bütünlüğü | PASSED |
| `test_encrypt_produces_different_ciphertexts` | Aynı metin için farklı şifreli çıktı üretilmesi | PASSED |
| `test_decrypt_tampered_ciphertext_raises` | Değiştirilmiş şifreli metinde `InvalidToken` fırlatılması | PASSED |
| `test_passphrase_hash_and_verify` | PBKDF2-HMAC-SHA256 parola özetleme ve doğrulama | PASSED |
| `test_verify_passphrase_malformed_hash` | Bozuk hash formatında `False` dönmesi | PASSED |



## Tespit Edilen ve Giderilen Bulgular
- **Python 3.9 Uyumluluğu:** `datetime.UTC` ve `X | None` kuralları için yerel Python 3.9 ortamını bozmayan `timezone.utc` ve `Optional[...]` yapısı korundu.
- **SonarCloud Reliability (PR #3):** `src/main.py` içindeki `/s/{secret_id}` rotasına eksik `secret_id` parametresi eklendi; `src/static/app.js` ve `src/static/reveal.js` dosyalarındaki asenkron çağrılar `void` operatörüyle işaretlendi.
- **CI Hattı:** `.github/workflows/ci.yml` içindeki yer tutucu komut yerine Python 3.11 kurulumu, bağımlılık yükleme, `ruff check src/ tests/` ve `pytest -v` adımları eklendi.
- **Tedarik Zinciri Güvenliği ve SonarCloud (PR #6):** Linux Python 3.11 bağımlılıkları SHA-256 hash'leriyle `requirements.lock` dosyasına kilitlendi; `Dockerfile` ve `ci.yml` üzerinde `--no-deps --only-binary :all: --require-hashes` etkinleştirildi ve SonarCloud `Quality Gate passed` alındı (Security/Reliability `A`, 0 açık bulgu).
- **Canlı Dağıtım Doğrulaması (25.12.2026):** `https://deaddrop-fti1.onrender.com` üzerinde `/health` (`200 OK`), not oluşturma (`201 Created`), hatalı parola (`403 Forbidden`), doğru parola (`200 OK`), çoklu okuma sonrası imha (`410 Gone`) ve süre dolumu (`410 Gone`) akışları doğrulandı.


## Bilinen Kısıtlar
- **SQLite satır kilitleme sınırı:** Üretimdeki PostgreSQL ortamında eşzamanlı okuma yarışları `SELECT ... FOR UPDATE` (`with_for_update()`) ile engellenir; yerel/test SQLite veritabanı bu ifadeyi yok saydığından paralel okuma garantisi PostgreSQL içindir.
- **Render ücretsiz plan uyku modu:** Hareketsizlikten sonra ilk istek 50 saniye veya daha fazla gecikebilir.
- **Python 3.9 yerel uyumluluk notu:** Docker ve CI Python 3.11 kullanır; yerel Windows Python 3.9.1 geliştirme ortamı için `timezone.utc` ve `Optional[...]` korunmuş (`# noqa: UP017`, `# noqa: UP045`) ve `requirements.txt` içinde `< "3.10"` ortam koşulu eklenmiştir.
- **Üretim imajı bağımlılıkları:** SonarCloud `S8544` kapsamında tek hash kilitli `requirements.lock` kullanıldığından test araçları (`pytest`, `ruff`) aynı kilit dosyasındadır.

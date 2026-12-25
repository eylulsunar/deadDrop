# Yapay Zeka Kullanım ve Hata Günlüğü

## Kullanılan YZ Araçları
- **Gemini (YZ Proje Rehberi):** Mevcut depo iskeletini bozmadan FastAPI backend (`src/`), minimal web arayüzü (`src/static/`), `pytest` test paketi, GitHub Actions CI yapılandırması, `Dockerfile`, Render dağıtım adımları ve hata ayıklama süreçlerinde adım adım rehberlik ve kod üretimi için kullanıldı.
- **SonarCloud (Otomatik Statik Kod Analizi):** Her PR'da Reliability ve Security kalite kapılarının denetlenmesi ve YZ ile üretilen koddaki risklerin yakalanması için kullanıldı.

## Başarılı Prompt Örnekleri
1. **Kısıtlı depo iskeleti içinde backend ve kriptografi kurulumu:** Verilen klasör yapısını koruyarak FastAPI, SQLAlchemy, Fernet şifreleme ve tek kullanımlık okuma/imha akışını adım adım istemek; çalışır `/health`, `/api/stats`, `/api/secrets`, `/status` ve `/reveal` uçlarını üretti.
2. **Ekran görüntüsü ve hata çıktısı tabanlı iteratif hata ayıklama:** Terminal çıktıları (`pip`, `uvicorn`, `pytest`, `ruff`), GitHub Actions logları ve SonarCloud PR bulgularını doğrudan paylaşarak her sorunun kök nedenine yönelik hedef düzeltmeler almak; Windows Python 3.9 uyumluluğu ve 16/16 yeşil geçen `pytest` paketi bu döngüyle kuruldu.
3. **Üretime hazır konteyner ve tedarik zinciri güvenliği sertleştirmesi:** Mevcut `Dockerfile` ve `.github/workflows/ci.yml` şablonlarını paylaşarak yapı bozulmadan root olmayan kullanıcı (`appuser`), `/health` tabanlı `HEALTHCHECK`, dinamik `PORT` ve SHA-256 hash doğrulamalı `requirements.lock` yapısının kurulmasını sağladı.

## YZ Hataları ve İnsan Müdahalesi
1. **Tek satırlık YAML komutunda `:all:` sözdizimi hatası (PR #5):**
   - *Hata:* YZ'nin `.github/workflows/ci.yml` için önerdiği `run: pip install --only-binary :all: -r requirements.txt` satırı tırnaksız yazıldığı için YAML ayrıştırıcısı `: ` dizisini anahtar-değer ayracı olarak yorumladı ve Actions çalıştırmaları (#10, #11, #12) satır 23'te `Invalid workflow file` hatasıyla düştü.
   - *Tespit ve Düzeltme:* GitHub Actions `Annotations` çıktıları incelenerek tespit edildi. Komut çok satırlı blok (`run: |`) içine alınarak `requirements.lock` ile birlikte güncellendi ve CI Pipeline tekrar yeşil geçti (PR #6, `#13` ve `main` `#14`).
2. **Bağımlılık kilitleme (`S8544`) güvenlik bulgularının ilk denemede kapanmaması (PR #4–#5):**
   - *Hata:* İlk çözüm önerileri yalnızca `pip` yükseltme satırını kaldırıp `--only-binary :all:` eklemekle sınırlı kaldı; SonarCloud `githubactions:S8544` ve `docker:S8544` güvenlik uyarıları açık kaldı ve PR #5'te Quality Gate `C` seviyesinde başarısız oldu.
   - *Tespit ve Düzeltme:* Uyarıyı arayüzde istisna (`Accepted`) olarak işaretlemek yerine, geçici bir GitHub Actions iş akışı (`generate-lock.yml`, `ubuntu-latest`, Python 3.11) ile `pip-compile --generate-hashes` kullanılarak `requirements.lock` üretildi, geçici iş akışı silindi ve `Dockerfile` ile `ci.yml` dosyalarında `--no-deps --only-binary :all: --require-hashes -r requirements.lock` etkinleştirildi. PR #6 sonucunda SonarCloud `Quality Gate passed` (`0 New issues`, `0 Accepted issues`, `0 Security Hotspots`) alındı.
3. **Yerel Python 3.9.1 uyumluluğunun gözden kaçması (`pytest` ve `cryptography`):**
   - *Hata:* YZ'nin önerdiği `ruff check --fix`, `timezone.utc` ifadelerini Python 3.11+ gerektiren `datetime.UTC` ile değiştirdi; ayrıca modern Python varsayımıyla yazılan `requirements.txt`, Windows Python 3.9.1 ortamında `psycopg2-binary`, `greenlet` ve `cryptography 43.0.3` kurulum/import hatalarına yol açtı.
   - *Tespit ve Düzeltme:* Yerel terminal ve `pytest` çıktılarıyla tespit edildi. `requirements.txt` içine `python_version` koşulları eklendi (`cryptography==40.0.2` yalnızca `< 3.10` için), `src/database.py` ve `src/main.py` içinde `timezone.utc` ve `Optional[...]` korunarak `# noqa: UP017` / `# noqa: UP045` işaretlendi. Sonuçta testler yerelde ve CI Python 3.11 ortamında yeşil çalıştı.
4. **SonarCloud Reliability bulguları, dosya adı okuması ve imza hatası (PR #3–#4):**
   - *Hata:* `/s/{secret_id}` rotasında `secret_id` parametresi unutuldu; `src/static/app.js` ve `reveal.js` içindeki asenkron çağrılar `void` ile işaretlenmedi ve PR #4'te `reveal.js` commit dışı kaldı. Ayrıca YZ, `src/__init__.py` dosyasını `_init_.py` sanıp yeniden adlandırma önerdi ve `ruff` `B008` düzeltmesinde `DB_DEPENDENCY = Depends(get_db)` ifadesini ilk denemede fonksiyon parametresi içine koydu.
   - *Tespit ve Düzeltme:* SonarCloud PR raporları, `git pull` / `git status` kontrolü ve satır bazlı inceleme ile yakalanıp `secret_id: str`, `void` işaretlemeleri ve modül seviyesinde `DB_DEPENDENCY` düzeltmeleri yapıldı; çift alt çizgili `__init__.py` korundu.

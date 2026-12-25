# Yapay Zeka Kodlama Asistanı Kuralları (DeadDrop)

1. **Dizin Yapısı:** Tüm uygulama kodları `src/` altında, tüm birim ve entegrasyon testleri `tests/` altında yer almalıdır.
2. **Teknoloji Yığını:** Backend için Python 3.11+ ve FastAPI, testler için `pytest`, lint için `ruff` kullanılmalıdır.
3. **Güvenlik:** Şifreleme anahtarı (`ENCRYPTION_KEY`) ve veritabanı bağlantısı (`DATABASE_URL`) asla koda gömülmemeli, `.env` veya ortam değişkenleri üzerinden okunmalıdır.
4. **Test Zorunluluğu:** Her yeni API uç noktası ve iş mantığı (şifreleme, TTL süresi, tek kullanımlık imha, parola hatası) için `tests/` altında en az bir otomatik test yazılmalıdır.
5. **Hata Yönetimi:** Süresi dolmuş veya imha edilmiş notlar için mutlaka `410 Gone`, yanlış parola için `403 Forbidden`, geçersiz girdi için `422/400` HTTP durum kodları dönülmelidir.
6. **Kod Kalitesi:** Her değişiklikten sonra `ruff check src/ tests/` ve `pytest -v` komutları çalıştırılarak temiz geçtiği doğrulanmalıdır.

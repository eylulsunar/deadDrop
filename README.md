# DeadDrop

## Proje Özeti
DeadDrop, parola, API anahtarı veya geçici metinleri oku-ve-imha-et (burn-after-reading) mantığıyla paylaşmaya yarayan bir web uygulamasıdır. Girilen notlar veritabanında Fernet (AES-128-CBC + HMAC) ile şifrelenerek saklanır; isteğe bağlı erişim parolaları PBKDF2-HMAC-SHA256 ile özetlenir ve okunma limiti dolduğunda veya geçerlilik süresi (TTL) bittiğinde kayıt kalıcı olarak silinir.

## Canlı Erişim
- **Canlı Uygulama:** [https://deaddrop-fti1.onrender.com](https://deaddrop-fti1.onrender.com)
- **Health Check:** [https://deaddrop-fti1.onrender.com/health](https://deaddrop-fti1.onrender.com/health)
- **API Dokümantasyonu (Swagger):** [https://deaddrop-fti1.onrender.com/docs](https://deaddrop-fti1.onrender.com/docs)

> **Not:** Uygulama Render ücretsiz planında çalıştığı için hareketsizlik sonrasında uyku moduna geçebilir; ilk isteğin yanıtlanması 50 saniye veya daha fazla sürebilir.

## Kurulum ve Çalıştırma

### Docker ile Çalıştırma
```bash
cp .env.example .env
# .env içindeki ENCRYPTION_KEY değerini geçerli bir Fernet anahtarı ile değiştirin:
# python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# Yerelde PostgreSQL kullanmayacaksanız DATABASE_URL satırını boş/yorum bırakın (SQLite kullanılır).
docker build -t deaddrop .
docker run --rm -p 8000:8000 --env-file .env deaddrop
```

### Yerel Python Ortamı ile Çalıştırma
```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn src.main:app --reload
```
Uygulama `[http://127.0.0.1:8000](http://127.0.0.1:8000)` adresinde, Swagger API dokümantasyonu `[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)` adresinde açılır.

### Test ve Lint
```bash
ruff check src/ tests/
pytest -v
```

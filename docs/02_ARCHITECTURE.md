# Sistem Mimarisi ve Tasarım - DeadDrop

## Sistem Mimarisi
```mermaid
graph LR
    Client[Tarayıcı / Web Arayüzü] -->|HTTPS / REST| API[FastAPI Backend]
    API -->|Fernet AES Şifreleme| Crypto[Crypto Servisi]
    API -->|SQLAlchemy / Async| DB[(PostgreSQL)]

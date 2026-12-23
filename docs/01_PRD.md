# Ürün Gereksinim Dokümanı (PRD) - DeadDrop

## Problem
Geliştiriciler, öğrenciler ve ekipler; API anahtarı, veritabanı parolası veya geçici erişim bilgileri gibi hassas verileri genellikle WhatsApp, Discord veya e-posta gibi kalıcı sohbet uygulamaları üzerinden paylaşmaktadır. Bu mesajlar sohbet geçmişinde sonsuza kadar kaldığı için ciddi bir güvenlik açığı oluşturur.

## Hedef Kitle
- Yazılım geliştirici ekipleri ve bilgisayar/yazılım mühendisliği öğrencileri
- Geçici şifre veya gizli metin paylaşması gereken son kullanıcılar

## Kullanıcı Hikayeleri
- Bir **gönderici** olarak, hassas bir metni şifreleyip maksimum okunma sayısı (ör. 1 kez) ve geçerlilik süresi (TTL) belirleyerek tek kullanımlık bir link oluşturmak istiyorum; böylece mesajım okunduktan sonra kalıcı olarak silinir.
- Bir **gönderici** olarak, gizli nota isteğe bağlı bir erişim parolası koymak istiyorum; böylece link yanlış kişinin eline geçse bile içerik okunamaz.
- Bir **alıcı** olarak, bana gelen linke tıklayıp notu tek seferde güvenli biçimde görüntülemek istiyorum.
- Bir **alıcı** olarak, daha önce okunup imha edilmiş veya süresi dolmuş bir linke girdiğimde net bir uyarı (`410 Gone`) görmek istiyorum.

## MVP Kapsamı
- Metin tabanlı gizli not oluşturma ve sunucu tarafında simetrik şifreleme (Fernet/AES) ile saklama
- Maksimum okunma sayısı (`max_views`) ve geçerlilik süresi (`ttl_minutes`) tanımlama
- İsteğe bağlı erişim parolası (`passphrase`) koruması
- Atomik "oku-ve-sil" mekanizması (okunma hakkı 0 olduğunda veya süre dolduğunda içeriğin kalıcı silinmesi)
- Not durumunu sorgulama (`GET /api/secrets/{id}/status`) ve sistem sağlık kontrolü (`GET /health`)
- Sade, mobil uyumlu web arayüzü

## Kapsam Dışı
- Kullanıcı üyelik / giriş (Authentication) sistemi
- Dosya veya görsel yükleme desteği
- SMS / e-posta ile otomatik link gönderimi
- Mobil uygulama (iOS/Android)

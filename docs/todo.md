# todo.md

Bu dosya, PRD §16'daki tarihsel sorun/kayıt girdileri için tutulur (S6–S10 referansları).

## Tarihsel notlar (scrape güvenliği / rate-limit)

- Düşük ve sabit hız: concurrency 1–2, istek arası 0.5–3 sn gecikme.
- Tek oturumu yeniden kullan; Akamai çerezleri istekler arasında geçerli kalır.
- Yanıtları diske cache'le; parser düzeltmesi yeniden istek gerektirmez.
- Ardışık 403/429'da dur ve bekle; zorlayarak retry ban'ı tetikler.
- Gece (Türkiye saati) ve günde en fazla 1–2 kez çalıştır.
- Sıfır sonuç dönen slug'ları tekrar denemek yerine atla.
- Rotasyon proxy / kimlik sahteciliği ile engeli aşmaya çalışma.
- "0 products" satırları: mini-buzdolabi gibi listing olmayan slug'lar olabilir; test et.
- 4k-android-tv / 4k-quantum-dot-tv gibi adlar smart-tv alt filtresi olabilir; ayrı listing değil.

## Güncel TODOs

- Kampanya başına Excel/CSV dosya düzeni (out/kampanyalar/ altında) — M3 (milestone-plan §3.3).
- Kampanya koşulları için fixture testi.
- Bayios importer ile sözleşme testleri (11 sütun, JSON, kampanya JSON).
- 1.0.0: üst üste 10 başarılı Actions koşusu; abort yolu testi.

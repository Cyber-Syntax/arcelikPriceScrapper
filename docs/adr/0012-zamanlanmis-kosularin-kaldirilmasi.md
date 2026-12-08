# ADR-0012: Zamanlanmış koşuların kaldırılması

- Durum: Kabul edildi
- Tarih: 2026-12-08
- İlgili: PRD v0.8 bölüm 13; ADR-0004, ADR-0011
- Karar veren: Ürün sahibi + geliştirici

## Bağlam

GitHub Actions workflow'u daha önce her ayın 1'i ve 15'inde 03:00 Europe/Istanbul
saatinde otomatik çalışıyordu. Ürün sahibi artık zamanlanmış koşu istemiyor; scrape'i
yalnızca manuel tetiklemek istiyor.

## Karar

1. .github/workflows/scrape.yml içindeki schedule/cron tetikleyicileri kaldırılır.
2. Workflow yalnızca workflow_dispatch ile manuel çalıştırılır; mevcut opsiyonel
   issues scrape:<slug> etiketi manuel alternatif olarak kalır.
3. Zamanlama ihtiyacı repo workflow'undan çıkarılır. Gerekirse yerel cron veya
   self-hosted runner gibi repo dışı bir mekanizma kullanılabilir, ancak bu ADR'nin
   kapsamında değildir.
4. README, PRD ve ADR dizini manuel tetikleme akışına göre güncellenir.

## Sonuçlar

Olumlu:

- Actions yalnızca istendiğinde çalışır; beklenmeyen ağ yükü ve 403 riski azalır.
- Koşu zamanı ve kapsamı manuel olarak kontrol edilir.

Olumsuz / dikkat:

- Otomatik aylık güncelleme yoktur; koşuların zamanında yapılması gerekir.
- Release yalnızca başarılı manuel koşuda güncellenir.

## Alternatifler

- Cron'u daha düşük sıklığa indirmek: ürün sahibi zamanlamayı tamamen kaldırmak istedi;
  reddedildi.
- Zamanlamayı repo dışı bir cron'a taşımak: workflow dışı operasyon; bu ADR'de uygulanmadı.

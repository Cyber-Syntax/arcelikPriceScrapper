# ADR-0011: Canlı fiyat önceliği ve fiyat değişim snapshot'ı

- Durum: Kabul edildi
- Tarih: 2026-11-30
- İlgili: PRD v0.7 D20/D38/D39; ADR-0002, ADR-0006
- Karar veren: Ürün sahibi + geliştirici

## Bağlam

Kategori listing sayfalarındaki fiyatlar her koşuda canlı okunur. Explicit ürünler ise
daha önce PDP'den çekilip data/explicit_products.json cache'ine yazılır. Aynı ürün hem
kategori listing'inde hem explicit cache'te görünebilir. Eski birleştirme kuralı "ilk
dolu fiyat" olduğu için explicit cache'teki eski fiyat canlı listing fiyatını ezebiliyordu.
Bu, fiyatın güncelliğini bozar.

Ayrıca manuel fiyat/indirim override'ı alan bazında uygulanmadığında yalnızca indirim
override'ı olan bir ürün, canlı fiyatı cache'ten gelen fiyatla değiştirebiliyordu.
Fiyat değişimlerini görünür kılmak için koşular arasında karşılaştırma da yoktu.

## Karar

1. Varsayılan live politikasında kategori listing fiyatı canlıdır ve explicit cache
   fiyatını ezer.
2. Varsayılan live politikasında explicit cache fiyatı yalnızca ürün hiçbir listing'de
   yoksa kullanılır. Listing'de görünen ama fiyatı olmayan üründe fiyat boş bırakılır;
   cache'ten fiyat doldurulmaz.
3. products.explicit_price_policy = "live" varsayılandır. "cache" yalnızca geriye dönük
   uyumluluk içindir; canlı fiyat önceliğini kapatmak için önerilmez.
4. Fiyat ve indirimli fiyat kaynakları ayrı izlenir: price_source ve discounted_source
   değerleri listing, pdp, cache, manual veya warranty olabilir. Manuel fiyat/indirim
   yalnızca açıkça ayarlanan alanı ezer; diğer alan canlı kaynaktan gelmeye devam eder.
5. Canlı fiyatlar data/price_snapshot.json ile önceki koşuya göre karşılaştırılır.
   Yalnızca canlı kaynaklar (listing/pdp) fiyat değişimi sayılır; cache'ten gelen bir
   indirim canlı değişim üretmez.
6. Kısmi/abort koşuda snapshot güncellenmez. İlk snapshot'ta yeni ürünler ve fiyatlı
   ürün sayısı loglanır; sonraki koşularda değişen/değişmeyen/yeni sayıları ve değişen
   ürünlerin ilk 20 satırı loglanır. Tam değişiklik listesi run_report.json'a yazılır.

## Sonuçlar

Olumlu:

- Kategori fiyatları her koşuda güncel kalır.
- Explicit cache yalnızca gerçekten listing'de olmayan ürünler için yedek olur.
- Fiyat değişimi görünür; ilk snapshot ve sonraki değişimler ayrı loglanır.
- Manuel override'lar alan bazında güvenli uygulanır.

Olumsuz / dikkat:

- Explicit-only ürünlerin fiyatı cache'ten gelir; canlı olduğu iddia edilmez.
- Listing'de görünen ama fiyatı olmayan bir ürün için cache'teki eski fiyat kullanılmaz; fiyat boş kalır.
- Fiyat snapshot dosyası repoya commit edilir; ilk koşudan sonra oluşur.

## Alternatifler

- Her explicit ürünü her koşuda PDP'den çekmek: 2300 ürün için ağır ve gereksiz; reddedildi.
- Cache fiyatını canlı fiyatla eşit kabul etmek: güncellik sorunu; reddedildi.
- Fiyat geçmişini yalnızca run_report'ta tutmak: koşular arası karşılaştırma yok; reddedildi.
- Snapshot'ı release artifact'ından okumak: CI'da ek indirme ve kırılganlık; reddedildi.

# arcelikPriceScrapper

Kısa kullanım rehberi. Ayrıntılı gereksinimler ve kararlar için docs/prd.md ve docs/adr/ altına bak.

## 0. Ne yapar?

- Seçili kategori sayfalarından ürün adı, kategori, perakende fiyat ve Oliz indirimli fiyatı çeker. Kategori fiyatları her koşuda canlı listing'den alınır; cache'lenmez.
- data/product_urls.txt içindeki açık ürün URL'lerini bir kez çekip data/explicit_products.json cache'ine yazar. Varsayılan live politikasında explicit cache fiyatı yalnızca ürün hiçbir listing'de yoksa kullanılır; aynı ürün listing'de varsa canlı fiyat kazanır.
- Bayios'un 11 sütunlu Excel şablonunu (Ürün ID ilk, Ürün Özellikleri JSON son) ve aynı verinin CSV'sini üretir.
- Her koşuda out/catalog_<stamp>.json + out/catalog.json (latest) üretir; JSON varsayılan formattır.
- Ürün anahtarı ID'dir; aynı ID birleşir, aynı ad farklı ID ise ayrı satır kalır ve raporlanır.
- Ek garanti ürün koşusunda ürünlerle birlikte gelir (ayrı komut/dosya yok); kampanyalar out/kampanyalar/ altında kampanya JSON'u üretir (kampanya başına Excel/CSV dosya düzeni M3'te).

## 1. Hızlı test (Bayios'a dokunmadan)

Kurulum:

    uv sync

Testler:

    uv run pytest --no-cov

Kategori listesini dosyaya yaz:

    uv run arcelikPriceScrapper list-categories

Bu komut out/categories.txt ve out/categories.toml dosyalarını üretir.

Tek kategoriyi test et:

    uv run arcelikPriceScrapper prices --only buzdolabi --format both --out-dir out-test

Tek ürünü test et:

    uv run arcelikPriceScrapper prices --only https://www.arcelik.com.tr/10-kg-kurutma-makinesi/1001-kmx-kurutma-makinesi --format csv --out-dir out-test

Beklenen çıktı out-test/ altında:

- catalog_<YYYYMMDD-HHMMSS>.json (her zaman)
- catalog.json (latest kopya)
- urunler_YYYYMMDD-HHMMSS.xlsx (--format excel/both)
- urunler_YYYYMMDD-HHMMSS_products.csv (--format csv/both)
- urunler_YYYYMMDD-HHMMSS_products_full.csv (--full ile)
- urunler_YYYYMMDD-HHMMSS_meta.csv
- run_report.json

Test için out-test kullan; gerçek out/ klasörünü ezme.

## 2. Tüm ürünleri çekip Bayios'ta kullanmak

1. config.toml içindeki [[categories.include]] listesini istediğin kategorilerle düzenle.
   Kategori slug'larını out/categories.toml içinden kopyalayabilirsin.
2. data/product_urls.txt içine özel/eski ürün URL'lerini her satıra bir URL olarak koy.
   # ile başlayan satırlar yorumdur.
3. İlk cache doldurmayı Actions'ta yap (tek sefer):

    gh workflow run scrape.yml -f command=prices -f format=json -f refresh_explicit=true

   Bu koşu, kara liste ve kategori kapsamından geçen eksik explicit URL'leri ve seçili ürünlerin specs'ini çeker.
   Workflow sonunda data/categories.json, data/explicit_products.json, data/specs_cache.json ve data/price_snapshot.json otomatik commit edilir.
   İlk koşu uzun sürebilir; timeout 360 dakikadır.

4. Normal koşu:

    uv run arcelikPriceScrapper prices --format json

   Cache'teki explicit ve specs kullanılır; --refresh-explicit yoksa tüm explicit yeniden çekilmez.
   max_auto_fetch, cache'te olmayan veya fetch = "always" olan explicit sayısı bu eşiği aşarsa otomatik fetch yapmaz (varsayılan 50).
   Excel/CSV yedeği için --format both kullan.

5. Bayios'a catalog.json veya --format both ise out/urunler_<stamp>.xlsx içindeki Ürünler sayfasını yükle.
   Ana sayfa 11 sütundur: Ürün ID, Ürün Adı, Kategori, 2 fiyat, 5 boş Bayios kolonu ve Ürün Özellikleri (JSON).
   Ürün ID kart/PDP'den gelir; garanti satırlarında boştur. Fiziksel Stok/Alış/Kredi/Nakit/Aktif Kampanya boş bırakılır.
   Özellikler tüm seçili ürünler için PDP'den çekilir; catalog_<stamp>.json ayrıca tüm kataloğu taşır.
   Zaman damgası dosya adında, Meta sayfasında ve products_full çıktısındadır.
   Ek garanti ayrı komut değildir; prices/all koşusunda ürünlerle birlikte gelir.

Not: --refresh-explicit yalnızca ilk cache doldurma içindir; normal schedule'da kullanılmaz. İlk dolum Actions'ta 360 dakika timeout ile yapılır.

## 3. GitHub Actions

Mevcut workflow:

- Schedule: her ayın 1'i ve 15'i, 03:00 Europe/Istanbul.
- Manuel: Actions ekranından workflow_dispatch veya gh ile.
- Workflow sonunda categories/explicit/specs/price_snapshot cache'leri otomatik commit edilir.

Tüm kategorileri manuel çalıştırma:

    gh workflow run scrape.yml -f command=prices -f format=both

Tek kategori:

    gh workflow run scrape.yml -f command=prices -f only=buzdolabi -f format=both

Fiyat + ek garanti + specs + kampanya:

    gh workflow run scrape.yml -f command=all -f format=both

Progress bar Actions/CI ortamında otomatik kapalıdır; loglar temiz kalır. Gerekirse --progress ile zorlanır.

Fiyat logları: her kategori için "canli listing'den alindi" satırı yazılır. Koşu sonunda "fiyatlar canli cekildi" ve "fiyat guncellemesi: X guncellendi, Y degismedi, Z yeni" özeti; değişiklik yoksa "fiyatlar degismedi" mesajı görünür. İlk snapshot'ta fiyatlı ürün sayısı ve yeni ürünler loglanır. Varsayılan live politikasında aynı ürün hem listing hem explicit ise canlı listing fiyatı kullanılır.

Cache akışı:

1. İlk doldurma: refresh_explicit=true ile manuel Actions koşusu.
2. Workflow çıkışında data/categories.json, data/explicit_products.json, data/specs_cache.json ve data/price_snapshot.json otomatik commit edilir.
3. Sonraki schedule koşuları refresh_explicit=false ile cache'i kullanır.
4. 2300 explicit ilk dolumda çekilir; sonra tekrar çekilmez.

İlk koşu 360 dakika timeout'a sahiptir; 90 dakika 2300 ürün + specs için yetmez.

## 3.1 Kampanya çıktısı

campaigns veya all komutu artık kampanya JSON'u üretir:

- out/kampanyalar/kampanyalar_<stamp>.json
- out/kampanyalar/campaigns.json (latest)
- JSON: id, name, category, url, date_text, start_date, end_date, conditions[], products[] (name, product_id, relationship, required_quantity), product_count, scraped_at.
- Katılım Koşulları JSON'da liste; Excel'de tek hücre.
- Ürünler: İlişki Türü = İlgili ürün; Gerekli Adet boş; URL/fiyat yok.
- Kampanya adı Bayios'ta ayrıca girilir.

Kampanya başına Excel/CSV dosya düzeni Hâlâ M3'te bekliyor; JSON desteği hazır. Ayrıntı: docs/bayios-entegrasyon.md.

## 3.2 Ürün özellikleri (M2)

- Tüm seçili ürünler için PDP'den teknik özellikler + ftc-text teknoloji metinleri çekilir.
- Her koşuda out/catalog_<stamp>.json + out/catalog.json (latest) yazılır; ana products 11. sütununda Ürün Özellikleri (JSON) bulunur.
- Varsayılan format json'dur; Excel/CSV için --format excel|csv|both kullan.
- Specs cache: data/specs_cache.json; yenilemek için --refresh-specs.
- Medya/gif/resim/video indirilmez; sadece metin.

## 4. Kategori kopyalama ve nvim gc

out/categories.toml içinde:

- Başlık/yol satırları ## ile başlar.
- TOML satırları tek # ile başlar.

Bir bloğu seçip config.toml'a yapıştırıp gc ile yorumları açarsan:

- ## başlık satırları # olarak kalır (yorum kalır).
- # [[categories.include]], # slug, # app_category satırları aktif TOML olur.

Örnek:

    ## [L2] Beyaz Eşya > Kurutma Makinesi [config]
    # [[categories.include]]
    # slug = "kurutma-makinesi"
    # app_category = "Kurutma Makinesi"

Tüm dosyayı config.toml'a yapıştırma; sadece istediğin blokları kopyala.

## 5. Kara liste ve ürün listesi (önemli)

- categories.exclude ağaç-duyarlıdır. Bir kategoriyi kapatınca alt kategorileri de kapanır.
- Kara liste explicit URL'ler için de geçerlidir. data/product_urls.txt içindeki bir URL,
  kategorisi kara listedeyse çekilmez ve çıktıya girmez.
- Kategorisi URL'den veya cache'ten çözülemeyen explicit URL'ler, kara liste varsa
  güvenli tarafta kalır ve atlanır. Bunları almak için inline app_category ver veya force = true kullan.
- İstisna: config.toml içinde inline [[products.include]] bloğunda force = true olan ürün
  kara listeye rağmen dahil edilir.
- --only URL manuel istisnadır; o tek URL kara listede olsa bile işlenir.
- missing.txt'i data/product_urls.txt içine yapıştırıp sadece istemediğin kategorileri
  categories.exclude içine yazabilirsin. Kara liste artık ürün listesinden önce gelir.
- Kara liste boşsa explicit URL'lerin tümü seçilir; yine de max_auto_fetch sınırı vardır.
- blog/ ile başlayan URL'ler ve blog kategori düğümleri config'den bağımsız olarak asla alınmaz; force ve --only URL bu kuralı aşamaz. categories.txt/toml'da blog görünmez.

Örnek inline istisna:

    [[products.include]]
    url = "https://www.arcelik.com.tr/..."
    force = true

## 5.1 Progress bar

- Terminal (TTY) ise otomatik açılır.
- GitHub Actions, CI veya TTY olmayan ortamda otomatik kapalıdır; loglar temiz kalır.
- Zorla açmak için --progress, kapatmak için --no-progress kullan.

Örnek görünüm:

    [##########----------] 3/7 kategoriler | 120 urun | 12s | kurutma-makinesi sayfa 2

## 6. Config hızlı bakış

    [categories]
    include_children = false
    exclude = ["tablet", "cep-telefonu", "bilgisayar", ...]

    [[categories.include]]
    slug = "kurutma-makinesi"
    # app_category = "Kurutma Makinesi"

    [products]
    include_file = "data/product_urls.txt"
    max_auto_fetch = 50
    explicit_price_policy = "live"  # live | cache

    [cache]
    categories_file = "data/categories.json"
    explicit_file = "data/explicit_products.json"
    specs_file = "data/specs_cache.json"
    price_snapshot_file = "data/price_snapshot.json"

    [campaigns]
    enabled = true

    [warranties]
    enabled = true      # prices/all icinde; ayri komut yok

    [output]
    format = "json"     # json | excel | csv | both (json her zaman)

## 7. Sık kullanılan komutlar

    # Kategori dosyaları
    uv run arcelikPriceScrapper list-categories

    # Tek kategori
    uv run arcelikPriceScrapper prices --only buzdolabi --format both

    # Tek ürün URL'si
    uv run arcelikPriceScrapper prices --only https://www.arcelik.com.tr/...

    # Kategori + o kategorinin açık ürünlerini zorla yenile
    uv run arcelikPriceScrapper prices --only kurutma-makinesi --refresh-explicit

    # Tüm config kategorileri + cache
    uv run arcelikPriceScrapper prices --format both --full

    # Sadece specs yenile (tum secili urunler)
    uv run arcelikPriceScrapper specs --refresh-specs --format json

    # Kampanyalar (out/kampanyalar/ altinda kampanya basina dosya)
    uv run arcelikPriceScrapper campaigns

    # Hepsi: urunler + ek garanti + specs + kampanyalar
    uv run arcelikPriceScrapper all --format both

## 8. Test

    uv run pytest --no-cov

## 9. Belgeler

- docs/prd.md
- docs/milestone-plan.md
- docs/m2-specs-plan.md
- docs/bayios-entegrasyon.md
- docs/spec.md
- docs/adr/0008-garanti-kosullar-dosya-duzeni.md
- docs/adr/0009-urun-id-ve-blog-istisnasi.md
- docs/adr/0010-specs-json-ve-11-sutun.md

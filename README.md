# arcelikPriceScrapper

Arçelik sitesinden ürün fiyatlarını, ek garanti fiyatlarını, ürün özelliklerini ve kampanyaları çeker; JSON, Excel veya CSV üretir. Ayrıntılı gereksinimler için [docs/prd.md](docs/prd.md), kararlar için [docs/adr](docs/adr/) altına bak.

## Hızlı özet

- Kategori fiyatları her koşuda canlı listing'den alınır; fiyat cache'lenmez.
- `data/product_urls.txt` içindeki açık/eski ürün URL'leri bir kez çekilir, sonra cache'ten kullanılır.
- Varsayılan live politikasında listing'de bulunan ürünün canlı fiyatı explicit cache fiyatını ezer.
- Ek garanti ayrı komut değildir; fiyat koşusunda ürünlerle birlikte gelir.
- Specs (teknik özellikler) cache'lenir; normalde yalnızca yeni ürünler için PDP'ye gidilir.
- Varsayılan çıktı JSON'dur. Excel/CSV için `--format both` kullan.
- GitHub Actions yalnızca manuel tetiklenir; otomatik zamanlanmış koşu yoktur.

## Hızlı kullanım

Kurulum:

```bash
uv sync
```

### En sık kullanılanlar

```bash
# Tek kategori: JSON + Excel/CSV
uv run arcelikPriceScrapper prices --only buzdolabi --format both

# Tüm seçili kategoriler: fiyat + ek garanti + specs
uv run arcelikPriceScrapper prices --format both

# Fiyat + ek garanti + specs + kampanya
uv run arcelikPriceScrapper all --format both

# Sadece kampanyalar
uv run arcelikPriceScrapper campaigns

# Specs cache'ini yenile (fiyat taraması da yapılır)
uv run arcelikPriceScrapper specs --refresh-specs --format json

# Tek ürün URL'si ile hızlı test
uv run arcelikPriceScrapper prices \
  --only https://www.arcelik.com.tr/10-kg-kurutma-makinesi/1001-kmx-kurutma-makinesi \
  --format json --out-dir out-test

# Kategori listesini ve slug'ları çıkar
uv run arcelikPriceScrapper list-categories
```

### Hangi komut ne çeker?

| Komut | Fiyat | Ek garanti | Specs | Kampanya |
| --- | --- | --- | --- | --- |
| `prices` | ✅ | ✅ | ✅ (cache + eksikler) | ❌ |
| `all` | ✅ | ✅ | ✅ (cache + eksikler) | ✅ |
| `campaigns` | ❌ | ❌ | ❌ | ✅ |
| `specs` | ✅ | ❌ | ✅ (yenileme) | ❌ |

**Fiyat + kampanya** için ya `all` kullan ya da iki komutu ayrı çalıştır:

```bash
uv run arcelikPriceScrapper prices --format both
uv run arcelikPriceScrapper campaigns
```

## Detaylar

### Fiyatlar

- Kategori fiyatları her koşuda canlı listing'den okunur.
- Explicit ürün fiyatı, ürün hiçbir listing'de yoksa cache'ten kullanılır.
- Aynı ürün hem listing'de hem explicit cache'te varsa canlı listing fiyatı kazanır.
- Fiyat koşusunda `data/price_snapshot.json` güncellenir; loglarda kaç fiyatın değiştiği/güncel kaldığı görünür.
- Kartta fiyat yoksa boş bırakılır; kategoriden gelen ürün için ayrıca PDP'ye gidilmez.

### Specs ne işe yarar?

- PDP'den teknik özellikler ve teknoloji metinleri çekilir.
- `catalog.json` içinde ve ana Excel/CSV sayfasının **11. sütununda** `Ürün Özellikleri (JSON)` olarak yer alır.
- Specs cache'i `data/specs_cache.json` dosyasındadır; medya/görsel indirilmez.
- Normal koşuda cache kullanılır. Tüm ürünlerin specs'ini baştan çekmek için `specs --refresh-specs` çalıştır.
- `prices` ve `all` zaten specs hattını çalıştırır; ayrıca specs komutuna gerek yoktur.

### `--refresh-explicit` ne işe yarar?

- `data/product_urls.txt` içine elle eklenen eski/özel ürün URL'lerini yönetir.
- İlk doldurmada bu URL'ler PDP'den çekilir ve `data/explicit_products.json` cache'ine yazılır.
- Sonraki normal koşularda cache kullanılır; ağ isteği atılmaz.
- `--refresh-explicit` cache'teki tüm explicit ürünleri yeniden çeker. 2300 ürün için ağırdır; normal koşularda kullanma.
- `max_auto_fetch` (varsayılan 50), cache'te olmayan **veya** `fetch = "always"` olan explicit ürün sayısı bu eşiği aşarsa otomatik fetch yapmaz. İlk büyük dolum için `refresh_explicit=true` kullan.

### Kategoriler ve kara liste

- `config.toml` içindeki `[[categories.include]]` listesi taranacak kategorileri belirler.
- `out/categories.toml` dosyasındaki hazır blokları config'e kopyalayabilirsin.
- `categories.exclude` ağaç-duyarlıdır: kapatılan kategorinin alt kategorileri de kapanır.
- Kara liste explicit URL'ler için de geçerlidir; `force = true` olan inline ürün istisnadır.
- `blog/` URL'leri ve blog kategori düğümleri hiçbir zaman alınmaz.

### Çıktılar

`out/` altında:

- `catalog_<zaman>.json` ve `catalog.json` (latest)
- `urunler_<zaman>.xlsx` (`--format excel|both`)
- `urunler_<zaman>_products.csv` (`--format csv|both`)
- `urunler_<zaman>_products_full.csv` (`--full`)
- `run_report.json`
- `kampanyalar/kampanyalar_<zaman>.json` ve `kampanyalar/campaigns.json`

JSON her zaman yazılır. Excel/CSV ana sayfa Bayios'un 11 sütunlu şablonudur: Ürün ID, Ürün Adı, Kategori, 2 fiyat, 5 boş kolon, Ürün Özellikleri JSON.

### GitHub Actions

- Zamanlanmış (cron) koşu yoktur; workflow Actions ekranından veya `gh` ile manuel tetiklenir.
- Workflow sonunda `categories/explicit/specs/price_snapshot` cache'leri otomatik commit edilir.

```bash
# Tek kategori
gh workflow run scrape.yml -f command=prices -f only=buzdolabi -f format=both

# Fiyat + garanti + specs + kampanya
gh workflow run scrape.yml -f command=all -f format=both

# Specs yenile
gh workflow run scrape.yml -f command=specs -f refresh_specs=true -f format=json

# İlk explicit cache dolumu (tek sefer)
gh workflow run scrape.yml -f command=prices -f refresh_explicit=true -f format=json
```

### Test

```bash
uv run pytest --no-cov
```

### Belgeler

- [docs/prd.md](docs/prd.md)
- [docs/adr](docs/adr/)
- [docs/bayios-entegrasyon.md](docs/bayios-entegrasyon.md)

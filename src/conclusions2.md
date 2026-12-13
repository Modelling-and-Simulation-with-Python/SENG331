## 7. Sonuçlar ve Yorum / Conclusions (v2)

Aşağıdaki sayılar 480 dk'lık boş-başlangıçlı vardiya, ortalama varış 3 dk, CRN ile 30–40 replikasyondur (ayrıntı Bölüm 5).

> **Not – orijinal notebook ile fark:** Baseline (1 hemşire, 6 yatak, 6 doktor) burada **40 replikasyonla** triyaj gecikmesi ≈ 60.0 ± 5.7 dk, sistemde kalma ≈ 89.7 ± 6.2 dk çıkar; orijinal notebook'ta **n\* = 331 replikasyonla** 62.4 ± 1.8 dk ve 93.0 ± 1.8 dk. Model ve seed'ler aynıdır (v2'nin ilk 40 replikasyonu orijinalin ilk 40 replikasyonuyla birebir aynıdır); fark yalnızca replikasyon sayısından gelir ve güven aralıkları çakışır. Raporlanacak kesin değerler orijinal notebook'takilerdir.

* **Hemşire (5.1):** İkinci hemşire triyaj gecikmesini **≈ 60 dk → 1.4 dk** düşürür; ama yatak/doktor 6'da kalırsa darboğaz odalara kayar (triyaj sonrası bekleme 7.6 → **51.8 dk**) ve ortalama sistemde kalma süresi sadece 90 → 78 dk iner. 2 hemşire için ortalama **sistemde kalma süresi**: **8 yatak + 8 doktor** → 39.7 dk (triyaj sonrası bekleme 11.3 dk, %13 hasta > 30 dk), **10 yatak + 10 doktor** → 30.3 dk (triyaj sonrası bekleme 1.5 dk, %0 hasta > 30 dk).
* **Yatak × doktor (5.2):** Yatak ve doktor **birlikte** darboğazdır: biri yetersizse diğerini artırmak işe yaramaz. 1 hemşirede 6 yatak + 6 doktor ≈ 8 dk bekleme verir; 6 yatağı koruyup doktoru 12'ye çıkarmak da, 6 doktoru koruyup yatağı 12'ye çıkarmak da **hiçbir şeyi değiştirmez** (hâlâ 8 dk). 4 yatak veya 4 doktor ise bekleme ≈ 68 dk. "Yatak artsın, doktor azalsın" (örn. 10 yatak, 4 doktor) kötü bir takas: yataklar hastalarla dolar ama hastalar **yatakta doktor bekler** (doktor kullanımı ≈ %98, doktor kuyruğu).
* **Öncelik (5.3):** Odalar sıkışıkken (2 hemşire, 8 yatak, 8 doktor) şiddete göre öncelik High hastaların triyaj sonrası beklemesini **−8.6 ± 2.5 dk**, Medium'unkini −7.1 ± 2.3 dk azaltır; bedelini Low hastalar öder (**+16.1 ± 5.9 dk**). Öncelik beklemeyi ortadan kaldırmaz, sadece kimin bekleyeceğini değiştirir.

**Genel:** Sistem kapasitesi zincirdir: triyaj → yatak → doktor. En dar halka neyse (1 hemşirede triyaj, 2 hemşirede yatak/doktor) onu artırmak işe yarar, diğerleri sonuçu değiştirmez.

**Not:** v2 orijinal modelin üst kümesidir (`yatak = doktor = 6`, `hemşire = 1`, öncelik kapalı → orijinalle birebir aynı sonuç). Ödev teslimi için orijinal notebook'u (`ER_Triage_Simulation.ipynb`) kullanın; v2'yi ekstra / bonus olarak sunabilirsiniz.

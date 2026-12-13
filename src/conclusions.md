## 9. Sonuçlar ve Yorum / Conclusions

Tüm sayılar 480 dk'lık (8 saat) boş-başlangıçlı vardiya, 331 replikasyon (β = 2 dk, %95 güven) içindir.

**Baseline (6 oda, ort. varış 3 dk)**
* Triyaj kuyruğu ortalama gecikmesi **62.4 ± 1.8 dk**, oda bekleme kuyruğu **8.4 ± 0.7 dk**; ortalama sistemde kalma süresi **≈ 93 dk**; hastaların **%82'si 30 dk'dan fazla** bekliyor. Kuyruklar ayrı ayrı ele alınırsa: triyaj kuyruğunda 30 dk'dan fazla bekleyen **%78.8 ± 1.2**, oda kuyruğunda **%4.9 ± 1.2**.
* Hemşire kullanımı **%99**, oda kullanımı **%92**. Vardiya sonunda ortalama **≈ 52 hasta** hâlâ sistemde (160 gelen, 109 taburcu).
* Sebep: triyaj hemşiresi ρ = 4/3 > 1. Triyaj kuyruğu sınırsız büyür; bu yüzden gecikmeler horizon uzadıkça artar (sonuçlar 8 saatlik vardiya için geçerlidir).

**Faktör etkileri** (CRN ile eşleştirilmiş, ayrıntı Bölüm 7 tablolarında; oda sayısının triyaj gecikmesine etkisi ve buradaki etkileşim **sıfırdır / anlamlı değildir**, diğer tüm etkiler %95 düzeyinde anlamlıdır)
* **Oda sayısı (4 → 8):** Triyaj gecikmesini **hiç değiştirmez** (triyaj odalardan önce gelir). Oda kuyruğu gecikmesini çok düşürür (ort. varış 3 dk: 71.5 → 0.2 dk; 6 dk: 19.1 → 0.03 dk) ve sistemde kalma süresini ortalama 34 dk azaltır.
* **Varış hızı (6 → 3 dk):** En güçlü faktör. Triyaj gecikmesi 3.8 → 62.4 dk, sistemde kalma süresi ortalama +71 dk, "30 dk'dan fazla bekleyen" oranı ortalama +69 puan.
* **Etkileşim:** Oda eklemenin faydası yüke bağlıdır. Ort. varış 6 dk iken 6 veya 8 oda yeterli (30 dk'dan fazla bekleyen ≤ %1), 4 oda yetersiz (≈ %32; odalarda ρ = 1). Ort. varış 3 dk iken 8 oda bile oda kuyruğunu eritir ama hastaların ≈ %79'u yine 30 dk'dan fazla bekler, çünkü darboğaz **triyaj hemşiresidir**.

**Sonuç:** Spesifikasyondaki yük altında sistemi iyileştiren şey oda eklemekten önce **triyaj kapasitesini** (ikinci hemşire) artırmaktır. Bu baseline notebook spesifikasyona sadık kalır; ikinci hemşire ile yatak/doktor ayrımının etkisi ek **`ER_Triage_Simulation_v2_interactive.ipynb`** notebook'unda ayrıca incelenmiştir.

**Ödev gereksinimleri kontrol listesi:** Event graph ✔ · SimPy kodu ✔ · ortalama gecikme / sistemde kalma süresi / time-average Q ve N / kullanım ✔ · B(t) ve Q(t) grafikleri ✔ · çoklu replikasyon + CI ✔ · β için replikasyon sayısı ✔ · faktör analizi ✔ · animasyon (bonus) ✔

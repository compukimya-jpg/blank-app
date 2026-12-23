# Bağ Laboratuvarı — Türkçe Kurallar v0.2

## 1. Kapsam

Bu belge önceki PDF projesinden bağımsız MVP kurallarıdır. 2–4 oyuncu, asimetrik kimyasal–askeri masa oyunu. Varsayılan düzey 2; bileşik reaksiyonlar düzey 3’te açılır.

Önemli düzeltmeler:

- Kaynak sayısı 9’dur.
- Isı, basınç ve pH oyuncu bazlıdır; yalnızca küresel tehlike ortaktır.
- Rehine, diyet, paralı asker, ekipman yükseltmesi, K_sp boğazları, kampanyalar ve hibrit doktrinler MVP dışında ertelenmiştir.
- Doktrin zaferleri 3 reaktör şartını içermez.
- Reaktörler yalnızca +2 kredi verir; kaynak üretimi ülkelerdendir.
- Bilimsel model ile oyun soyutlaması ayrılmıştır.

## 2. Bileşenler ve kart destesi

- 9 kaynak: `H+, OH-, S, F, G, W, M, C, I`.
- 60 kart: 12 kaynak, 12 reaksiyon, 12 sabotaş, 12 savunma, 12 diplomasi.
- 10 ülke, 4 reaktör, 12 `brine` belirteci ve diğer oyun belirteçleri.

| Tür | Dağılım |
|---|---|
| Kaynak | `H+×2, OH-×2, W×2, S, F, G, M, C, I` = 12 |
| Reaksiyon | 8 temel + 4 bileşik = 12 |
| Sabotaş | `shield_break×4, ap_drain×4, heat_raise×2, pressure_raise×2` = 12 |
| Savunma | `shield_plus×6, heat_cool×3, pressure_relief×3` = 12 |
| Diplomasi | `truce×4, trade×4, gift×2, betrayal×2` = 12 |

## 3. Ülkeler ve başlangıç

Ülke komşulukları ve reaktör bağlantıları `game/data.py` içinde tek kaynak olarak tutulur. D-02 ve D-09 bilinçli olarak `M` kaynağını paylaşır.

| Oyuncu sayısı | Başlangıç ülkeleri |
|---|---|
| 2 | D-06, D-07 |
| 3 | D-06, D-07, D-03 |
| 4 | D-06, D-07, D-03, D-02 |

Diğer ülkeler nötrdür. D-03 ve D-10 bir başlangıç bombası taşır; sahibi olduğunda oyuncuya, nötrse ülkeye aittir.

Her oyuncu: HP 14, AP 4, kredi 4, başlangıç eli 5. DF dışındaki doktrinlerde zırh 0, DF’de 1’dir. Isı 0, basınç 0, pH 7’dir. El sınırı 7’dir; dolu ele yeni kart gelirse kart atılır.

## 4. Sayaclar

Oyuncu bazlı:

- Isı 0–8. Isı 8’e ulaşırsa **erime**: zırhı delerek −2 HP, ısı 3’e döner, tehlike +1 artar.
- Basınç eşiği 6’dır; ısı ≥5 ise 4’tür. Patlamada normal zırh emilimi sonrası −3 HP, basınç 0, tehlike +1 olur.
- pH 1–14. Dönem başında pH ≤2 veya ≥12 ise 1 zırh kaybedilir.

Küresel tehlike 1–5 ve başlangıç değeri 3’tür:

| Tehlike | Yeni turun başlangıcındaki etki |
|---|---|
| 1–2 | Etki yok |
| 3 | Her aktif oyuncuya +1 ısı |
| 4 | Her aktif oyuncuya +1 ısı ve +1 basınç |
| 5 | Her aktif oyuncuya +2 ısı ve +1 basınç |

Tehlike 5’teyken yeni artış istenirse hemen küresel patlama: her aktif oyuncuya zırhı delen −2 HP ve tehlike 3’e döner.

## 5. Tur sırası ve eylem maliyetleri

1. **Başlangıç:** AP = 4 + önceki zincir bonusu; her ülke için +1 kredi ve kaynak kartı; her reaktör için +2 kredi; aktif ittifak varsa +1 kredi; 1 kart çekilir; pH ve geciken radyoaktif etkiler uygulanır.
2. **Eylemler:** AP harcanır. Pazar alım/satımı AP kullanmaz.
3. **Bitiş:** Mevcut oyuncunun doktrin zaferi kontrol edilir; sıra diğer oyuncuya geçer. Tur sonu tehlike etkileri uygulanır. 12. turdan sonra VP ile kazanılır.

| Eylem | Maliyet |
|---|---|
| Komşu ülkeye hareket | 1 AP |
| Nötr ülkeyi iddia etme | 1 AP +1 VP |
| Düşman ülkeye saldırı | 1 AP, ülkeye 2 hasar |
| Bağlı reaktöre saldırı | 1 AP, reaktöre 2 hasar |
| Reaksiyon | 1 AP; katalizör aktifse 0 AP |
| Sabotaş kartı | 1 AP |
| Savunma/diplomasi kartı, ihanet hariç | 0 AP |
| İhanet | 1 AP |
| Bomba yapımı | 1 AP + `F + G + C` |
| Bomba kullanımı | 1 AP |
| Doktrin gücü | 1 AP, tur başına bir kez |
| İttifak kurma | 1 AP |
| Pazar kartı/kaynak alımı | 2 kredi, AP yok |
| Kart satışı | +1 kredi, AP yok |
| Müttefikten bomba alımı | 4 kredi, AP yok |

## 6. Hareket, savaş ve kontrol

- Nötr ülkeye hareket kontrolü ve +1 VP verir.
- Düşman ülkeye girilemez; önce saldırılır.
- Ülke HP’si 0 olunca kontrol değişir, ülke HP’si 6’ya döner, önceki sahibi zırhı delen −2 HP alır, saldırgan +1 VP alır.
- Reaktör HP’si 0 olunca kontrol değişir ve saldırgan +2 VP alır.
- `pierce` önce HP’ye doğrudan hasar verir; kalan hasar zırh tarafından emilir, sonra HP’ye ulaşır.

## 7. Temel reaksiyonlar

Reaksiyon kartı ve girdiler tüketilir. Çıktılar ele eklenir; el sınırı 7’dir.

| Reaksiyon | Düzey | Girdiler | Çıktı/etki |
|---|---|---|---|
| Nötralizasyon | 1 | `H+ + OH-` | `S`, +1 ısı, pH 7, +2 zırh, −1 tehlike, +1 VP |
| Yanma | 1 | `F + G` | +2 ısı, +1 basınç, +1 VP |
| Korozyon | 1 | `M + H+` | `S`, hedefe −1 zırh, +1 VP; hidrojen MVP’de kaynak değildir |
| Seyreltme | 1 | `H+ + W` | pH’ı 1 adım nötre yaklaştırır, +1 VP |
| Çözünme | 2 | `S + W` | +1 `brine`, +1 VP |
| Kristalleşme | 2 | +1 `brine`, ısı <5 | `S`, +1 zırh, +1 VP |
| Kataliz | 2 | `C` | `C` geri verilir; bu turdaki sonraki reaksiyon 0 AP, +1 VP |
| Radyoaktif bozunum | 2 | `I`, tehlike <4 | Hedefe 2 tur sonra 1 HP gecikmeli hasar, +1 VP |

## 8. Bileşik reaksiyonlar — düzey 3

| Kart | Girdiler | Sonuç |
|---|---|---|
| solution_cycle | `S + W` | Çözünme → kristalleşme; `S` ve +1 zırh, +2 VP |
| neutralize_dissolve | `H+ + OH- + W` | Nötralizasyon → çözünme; +1 `brine` ve nötralizasyon etkileri, +2 VP |
| corrosion_dissolve | `M + H+ + W` | Korozyon → çözünme; +1 `brine`, hedefe −1 zırh, +2 VP |
| crystallize_dissolve | +1 `brine` ve `W` | Kristalleşme → çözünme; `brine` geri döner ve +1 zırh, +2 VP |

Zincir kuralı: Bu turdaki önceki reaksiyonun çıktısı sonraki reaksiyonun girdisiyse bir sonraki tur +1 AP verilir. Bileşik reaksiyonlar her zaman bonus verir.

## 9. Doktrinler

| Doktrin | Tur başına güç | Tur sonunda zafer şartı |
|---|---|---|
| TH | 1 AP + 1 ısı → hedefe 1 hasar | Isı 5–7 iki ardışık kendi turunda |
| GS | 1 AP + 1 basınç → hedefe 1 hasar | Rakip basıncında iki patlama ve kendi basıncın eşik altında |
| DF | 1 AP + 1 ısı → +1 zırh | Zırh ≥4 ve en az 3 ülke |
| NU | 1 AP → zırhın 1’ini delen 1 hasar ve +1 tehlike | Tehlike ≥4 ve en az 2 reaktör |

Başka bir oyuncunun sabotaş kartıyla oluşturduğu patlamalar GS için sayılır; kendi ve küresel patlamalar sayılmaz.

## 10. Bombalar ve diplomasi

- Bomba `F + G + C` ve 1 AP ile yapılır. Bu gerçek üretim talimatı değildir, oyun soyutlamasıdır.
- Bomba, mevcut ülkenizle sınır komşusu olan rakibe 4 doğrudan hasar verir ve +1 VP kazandırır.
- Müttefike kullanım ihanettir: ittifakı bozar ve tehlike +1 artırır.
- İttifak mevcut tur dahil 3 tur sürer ve tur başında +1 kredi verir.
- Müttefikten bomba 4 kredidir. Ateşkes tehlikeyi 1 düşürür, ticaret +1 kredi verir, hediye müttefike +1 kredi aktarır.

## 11. Eleme ve zafer

HP 0 olan oyuncu elenir; ülkeleri ve reaktörleri nötr olur. Saldırgan kaynak kartlarının yarısını (aşağı yuvarlayarak) ve tüm bombaları alır, kredi almaz. Diğer kartlar atılır. Küresel eleme varsa ganimet aktarılmaz.

Zafer önceliği:

1. Son aktif oyuncu.
2. 4 reaktörden 3’ünü kontrol etmek — anında.
3. Kendi doktrininin tur sonu şartı.
4. 12. tur sonunda en yüksek VP; eşitlik paylaşılmış zaferdir.

VP: temel reaksiyon +1, bileşik +2, nötr ülke iddia +1, ülke ele geçirme +1, reaktör +2, doktrin vuruşu +1, bomba vuruşu +1.

## 12. Örnekler ve doğrulama

- Nötralizasyon pH 5’te `H+ + OH-` ile `S`, ısı 1, pH 7, zırh +2 ve tehlike −1 verir; ikinci ısı etkisi eklenmez.
- Isı 5, basınç 3 iken `F + G` yanması: ısı 7, basınç 4 olur; eşik 4 olduğu için −3 HP, basınç 0, tehlike +1 uygulanır.
- Tehlike 5’te ek artış herkese −2 doğrudan HP ve tehlikeyi 3’e dönüştürür.

Doğrulama:

- `python -m unittest discover -s tests -v`: 18 birim testi geçti.
- `python -m game.simulation --games 100 --seed 42 --level 2`: 100 oyun tamamlandı, ortalama 7.18 tur. Rassal politika ve farklı koltuk konfigürasyonları nedeniyle denge kanıtı değildir.

Ertelenenler: rehine/diyet, paralı asker, ekipman, K_sp boğazları, hibrit doktrinler ve kampanyalar.

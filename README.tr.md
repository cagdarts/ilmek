<p align="center"><img src="docs/icon.png" width="112" height="112" alt="Turuncu bir kedi yılan"></p>
<h1 align="center">İLMEK</h1>
<p align="center">Çocuklar için, retro el konsolunda çalışan, reklamsız bir yılan arenası.</p>
<p align="center">
  <a href="https://cagdasagirtas.com/ilmek"><b>▶ Tarayıcıda oyna</b></a> ·
  <a href="https://github.com/cagdarts/ilmek/releases/latest/download/Ilmek-Anbernic.zip"><b>⬇ Anbernic için indir</b></a><br>
  Ücretsiz · Açık kaynak (MIT) · Reklamsız · İnternetsiz çalışır · <a href="README.md">English</a>
</p>
<p align="center"><img src="docs/handheld.webp" width="720" alt="Mavi bir RG40XX H çiziminin ekranında İLMEK: Köpekbalığı yılan, kral aksolotu söküp ipini topluyor, çubuklar da birlikte oynuyor"></p>

## Neden?

Çocuklar yılan arenası oyunlarını çok seviyor. Ama bu oyunların çoğu iPad'de, reklamların ve satın alma tekliflerinin arasında.

Aynı eğlence bunların hiçbiri olmadan küçük bir el konsoluna sığar mı diye merak ettik. Sığıyormuş. İLMEK, Anbernic RG40XXH'de çalışıyor: Konsolu açıyorsun, yılanını seçip oynuyorsun. Oyun internete bağlanmıyor, içinde satılan bir şey yok, istemediğin hiçbir şeyi göstermiyor.

Bizim için güzel bir proje oldu, çocuklar için de daha güvenli bir oyun ortamı.

## Nasıl oynanır?

Yumak ve düğme topladıkça uzarsın. Kafan bir rakibe ya da kilimin kenarına çarparsa sökülürsün.

**Yılanını seç.** Kedi, panda, kurbağa, tavşan, ejderha, arı, köpekbalığı ya da aksolotl. Sekizi de baştan açık.

<img src="docs/pick.webp" width="400" alt="Hayvan yılanlar arasından seçim yapılıyor, sonra oyun başlıyor">

**İlmek at.** Kendi gövdene değince yanmazsın. Halka kapanır, içinde kalanlar iki kat sayılır.

<img src="docs/loop.webp" width="400" alt="Dökülen ipin çevresinde halka kapanıyor ve 16 puan geliyor">

**Kralı sök.** En uzun yılan irileşir ve taç takar, bir ok da nerede olduğunu gösterir. Önünü kesersen ipinin %90'ını döker.

<img src="docs/king.webp" width="400" alt="Köpekbalığı yılan, iri kral tavşanı söküp ipini topluyor">

| | Anbernic | Tarayıcı |
|---|---|---|
| Yön | Sol çubuk ya da yön tuşu | Fare ya da ok tuşları |
| Hızlan | Sağ çubuk, A B X Y ya da omuz tuşları | Fare tuşunu ya da Boşluk'u basılı tut |
| Duraklat | START | P |
| Ses | SELECT | M |
| Dili değiştir | Yılan ekranında B | Yılan ekranında Esc ya da oyunun altındaki düğme |
| Çık | MENU, sonra yeniden MENU | |

Telefon ve tablette web sürümü ekranda bir çubuk ve hızlanma düğmesi gösterir.

cagdasagirtas.com'daki sayfa ziyaretleri ve oynama süresini Google Analytics ile ölçer. İndirilen `ilmek.html` ve Anbernic sürümü hiçbir şey göndermez.

## Anbernic'e kurulum

1. [Ilmek-Anbernic.zip](https://github.com/cagdarts/ilmek/releases/latest/download/Ilmek-Anbernic.zip) dosyasını indirip aç.
2. `Ilmek.sh` dosyasını, `ilmek` klasörünü ve `Imgs/Ilmek.png` resmini SD karttaki `Roms/APPS` içine kopyala. Resim, orada zaten bulunan `Imgs` klasörüne girer.
3. Konsolda **APPS** bölümünü aç, **Ilmek**'i seç.

PORTS bölümünde de görünsün istersen [device-ports](device-ports) klasörünün içindekileri `Roms/PORTS` içine kopyala.

İki sürüm de Türkçe ve İngilizce. Oyun açılınca dili sorar, son seçtiğin dil hazır gelir.

### Hangi modeller?

Paket, **Allwinner H700** çipli ve orijinal Anbernic sistemini kullanan konsollar için hazırlandı.

| Model | Ekran | Durum |
|---|---|---|
| **RG40XX H** | 640×480 | ✅ Gerçek cihazda denendi |
| RG28XX, RG35XX Plus, RG35XX 2024, RG35XX H, RG35XX SP, RG35XX Pro, RG40XX V | 640×480 | Çalışması beklenir, henüz denenmedi |
| RG34XX, RG34XX SP | 720×480 | Çalışması beklenir, henüz denenmedi |
| RG CubeXX | 720×720 | Çalışması beklenir, henüz denenmedi |

RG40XX H'de bir kare 8-15 ms sürüyor, sınır 33 ms. Oyun geniş ve kare ekranlara kendini uyduruyor; bunu o konsollarda değil, bilgisayarda denedik. Çubuğu olmayan modellerde yön tuşu ve düğmelerle oynanır. muOS ve Knulli gibi başka sistemler denenmedi.

Başka bir modelde çalıştırdın mı? [Bize yaz](https://github.com/cagdarts/ilmek/issues), tabloyu güncelleyelim.

## Yenilikler

Sürüm numarası oyunun ilk iki ekranında yazar.

**[1.2.0](https://github.com/cagdarts/ilmek/releases/tag/v1.2.0)** · 29 Aralık 2026
- Kral yaklaşık üçte bir irileşir, artık boyundan da belli olur. Tacı kaybedince eski haline döner.
- Her yılan uzadıkça daha çok kalınlaşır.
- Oyunda sürüm numarası görünür.

**[1.1.0](https://github.com/cagdarts/ilmek/releases/tag/v1.1.0)** · 29 Aralık 2026
- Oyun dil menüsüyle açılır: Türkçe ya da English.
- El konsolu sürümü baştan sona İngilizce de oynanır.

**[1.0.2](https://github.com/cagdarts/ilmek/releases/tag/v1.0.2)** · 28 Aralık 2026
- Bozulan kayıt dosyası artık oyunun açılmasını engellemez.
- Tarayıcı sürümü dışarıya giden bütün bağlantıları kendisi engeller.

**[1.0.1](https://github.com/cagdarts/ilmek/releases/tag/v1.0.1)** · 28 Aralık 2026
- Tarayıcı sürümünde kral ekrana girince oyunun donması düzeltildi.

**[1.0.0](https://github.com/cagdarts/ilmek/releases/tag/v1.0.0)** · 28 Aralık 2026
- Tarayıcı ve Anbernic RG40XXH için herkese açık ilk sürüm.

## Yapılacaklar

Sırada:

- Puan ve ilk 10 tablosu
- Kilimde bonuslar, örneğin mıknatıs iğne
- Kendi yılanını yap
- Parayla değil, oynayarak açılan yeni yılanlar
- Her hayvana küçük bir özellik
- Zorluk seçimi
- İlk maçta kısa bir öğretici

Sonrası için fikirler: kendi kuralları olan kilimler, son kilimde dev yılan, aynı cihazda iki kişi, nazik bir mola hatırlatması.

Bir fikrin mi var? [Buraya yaz](https://github.com/cagdarts/ilmek/issues).

## Kendin derle

Python 3, `numpy` ve `Pillow` gerekir. Testler için ayrıca Node.js ve SDL2 lazım.

```bash
python3 tools/build.py      # çizimleri ve sesleri üretir, dist/ilmek.html dosyasını yazar
bash tests/run_all.sh       # derler, test eder, dist/Ilmek-Anbernic.zip paketini yapar
```

- `shared/rules.json`: iki sürümün ortak oyun kuralları. `shared/en.json`: İngilizce metinler.
- `web/` tarayıcı sürümü, `device/` el konsolu sürümü: Python'un kendi kütüphanesi ve konsolda zaten bulunan SDL2.
- `tools/`: bütün çizimleri ve sesleri kodla üretir.

Kurallar yalnızca tam sayılarla çalışır, bu yüzden JavaScript ve Python sürümleri birebir aynı oyunu oynatır. Testler bunu denetler.

## Emeği geçenler

[Çağdaş Ağırtaş](https://cagdasagirtas.com), Claude Code ile yaptı. Yumak çizimlerinde ve ses efektlerinde Codex'ten yardım alındı. Karakterler, çizimler, müzik ve sesler özgündür.

Oynanışı Snake.io'dan esinlenmiştir. Kooapps ile bir bağlantısı yoktur.

Konsol görseli bizim çizimimizdir. Anbernic ile bir bağlantısı yoktur. [MIT Lisansı](LICENSE).

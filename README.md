# SaloneCepte Studio

Ekran kaydı için **koreografi tabanlı otomasyon** uygulaması. Kod yazmadan,
UI'dan adım adım bir sahne kurarsın (mouse'u şuraya götür, tıkla, şunu yaz,
bekle, kaydır); "Kaydet"e bastığında Chrome tam ekran açılır, adımlar
sinema gibi **yumuşak (easing'li) mouse hareketiyle** oynatılır ve ekran
ffmpeg ile MP4'e kaydedilir.

## Özellikler

- **Sahne kütüphanesi** — birden fazla senaryo kaydet, kopyala, düzenle.
- **Adım tipleri:** Mouse Hareketi · Tıklama · Metin Yaz · Tuş/Kısayol · Kaydırma · Bekle.
- **Yakalama Modu (hafif):** Karartma/overlay/HUD **yok**. Global mouse dinleyicisi tıkladığın konumu adım olarak alır; geri bildirim uygulama penceresinde görünür. Chrome'u istediğin ekranda (ikinci monitör veya ayrı Space) tam ekran sen açarsın, hedeflere tıklarsın. Uygulama penceresine gelen tıklamalar (Bitir vb.) otomatik yok sayılır.
- **İkinci ekran / monitör:** Kayıt hangi ekranı yakalayacağını Ayarlar → *Kayıt ekranı* ile seçersin (*Ekranları Listele* → örn. `Capture screen 1`). Mouse oynatma ve kayıt o ekranda olur; koordinatlar global olduğu için hem monitör hem Space senaryosunda tutarlıdır.
- **Chrome'u sen aç:** Varsayılan olarak uygulama Chrome açmaz — pencereyi kendin tam ekran açarsın. İstersen Ayarlar'dan "Chrome'u uygulama açsın"ı etkinleştir.
- **Global kısayollar (her zaman açık, Chrome'da bile):** `⌃⌥⌘` (Control+Option+Command) tabanlı — macOS ve Chrome bu kombinasyonu kullanmaz, **hiçbir şeyle çakışmaz**. `⌃⌥⌘C` tıklama · `⌃⌥⌘M` mouse · `⌃⌥⌘W` bekle · `⌃⌥⌘T` metin · `⌃⌥⌘K` tuş · `⌃⌥⌘S` scroll. Mouse'u konuma götür → kısayola bas → o konum için adım eklenir (uygulama arka planda olsa bile). Tuşlar **fiziksel keycode** ile algılanır (Option'ın aksanlı karakterleri algılamayı bozmaz).
  - **İlk kurulum / çalışmıyorsa:** `⌃⌥⌘…` bir şey yapmıyorsa neredeyse her zaman **Input Monitoring (Giriş İzleme)** izni eksiktir. Doğrulamak ve klavyenin gerçek keycode'larını görmek için: `.venv/bin/python tools/diagnose_input.py` çalıştır — tuşlara basınca satır çıkmıyorsa izni ver (Sistem Ayarları → Gizlilik ve Güvenlik → Giriş İzleme → Terminal/Python ekle) ve terminali yeniden başlat.
- **Dinamik süre (mesafeye göre):** Mouse hareket/tıklama adımları varsayılan **otomatik hız** — oynatmada süre `mesafe ÷ hız` olarak hesaplanır, böylece kısa/uzun tüm hareketler **aynı hızda ve smooth**. Hızı Ayarlar → *Mouse hızı (px/sn)* ile verirsin. Bir adımı elle ayarlamak istersen Adım Ayarları'nda "Otomatik" kutusunu kapatıp manuel süre girersin.
- **Filmik hareket:** cubic ease-in-out ile 120fps interpolasyonlu, akıcı imleç.
- **Ekran kaydı:** ffmpeg (macOS `avfoundation`, Windows `gdigrab`, Linux `x11grab`).
- **Kayıt ekranı seçimi:** Ayarlar → *Kayıt ekranı* açılır kutusundan hangi monitörün
  kaydedileceğini seç. **Cihazları Tara**'ya basınca bağlı ekranlar (`Capture screen N`)
  ve ses aygıtları listelenip kutulara doldurulur; birden fazla monitörde artık metin
  yazmadan doğru ekranı seçebilirsin.
- **Ses (varsayılan KAPALI):** Ne mikrofon ne de sistem sesi otomatik alınır. Ayarlar'da
  **Mikrofon sesini kaydet** ve **Ekran / sistem sesini kaydet** için ayrı ayrı toggle var;
  açıp cihazını seçince kayda ses eklenir. macOS'ta sistem/ekran sesi için sanal bir ses
  aygıtı (ör. **BlackHole**) kurulu olmalıdır — kuruluysa tarama listesinde görünür.
- **Çıktı klasörü, FPS, geri sayım, imleç göster** — ayarlardan seçilir.
- **Çökme koruması:** Uygulama beklenmeyen bir hatada kapanmaz; hata
  `~/Library/Application Support/SaloneCepte Studio/logs/crash.log`'a yazılır ve
  uygulama çalışmaya devam eder. (macOS'ta global klavye dinleyicisinin sistem
  olaylarında yol açtığı bilinen çökme kök nedeninden giderildi.)
- **Önizle** (kayıtsız) veya **Kaydet** (kayıtlı) modları.

## Kurulum

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
brew install ffmpeg      # macOS (yoksa)
```

## Çalıştırma (kaynaktan)

```bash
.venv/bin/python run.py
```

## Uygulama olarak build (macOS .app)

```bash
.venv/bin/pip install pyinstaller
QT_QPA_PLATFORM=offscreen .venv/bin/python tools/make_icns.py   # logo → assets/icon.icns
.venv/bin/pyinstaller --noconfirm SaloneCepteStudio.spec
```

Sonuç: **`dist/SaloneCepte Studio.app`** — çift tıklayıp açabilirsin (Applications'a
sürükleyerek kurabilirsin). İlk açılışta imzasız olduğu için macOS uyarabilir:
sağ tık → **Aç** de. `ffmpeg` sistemde kurulu olmalıdır (`brew install ffmpeg`).

## Veri & kalıcılık

Sahneler ve ayarlar otomatik olarak kalıcı bir yere kaydedilir; uygulamayı
kapatıp açsan da (build'i yeniden alsan da) durur:

```
~/Library/Application Support/SaloneCepte Studio/scenes/*.json
~/Library/Application Support/SaloneCepte Studio/settings.json
```

Kayıt videoları varsayılan olarak `~/Movies/SaloneCepte Studio/` (Ayarlar'dan değişir).

**Export / Import:** Sol paneldeki **⤓ Dışa Aktar** seçili sahneyi `.json` olarak
dışa aktarır; **⤒ İçe Aktar** bir `.json`'u kütüphaneye ekler (yeni id ile —
mevcut sahnenin üzerine yazmaz). Böylece sahneleri yedekleyip paylaşabilirsin.

## macOS izinleri (önemli)

İlk çalıştırmada iki izin gerekir. **Sistem Ayarları → Gizlilik ve Güvenlik**:

1. **Erişilebilirlik** — mouse/klavye kontrolü için. Terminal'i (veya Python'u) ekle.
2. **Ekran Kaydı** — ffmpeg kaydı için. Aynı uygulamayı ekle.

İzin verdikten sonra Terminal'i **yeniden başlat**.

> **Koordinat tutarlılığı:** Yakalama ve oynatma aynı global ekran koordinat
> uzayını (pynput) kullanır. Bu yüzden Chrome'u nerede açtığın (ikinci monitör
> ya da ayrı bir tam ekran Space) fark etmez — yeter ki kayıt anında pencere
> aynı yerde/tam ekran olsun.

## Nasıl kullanılır

1. Chrome'u kaydetmek istediğin **ekranda tam ekran** aç (ikinci monitör veya ayrı Space).
2. (İlk kez) Ayarlar → **Kayıt ekranı** → *Ekranları Listele* → ikinci monitör için
   örn. `Capture screen 1` yaz. Tek monitör/Space kullanıyorsan varsayılan yeterli.
3. Sol taraftan **+ Yeni Sahne** oluştur.
4. **◎ Yakalama Modu**'na bas → Chrome'da hedeflere **tıkla** (karartma/pencere yok);
   her tıklama adım olur, geri bildirim uygulama penceresinde görünür. Bitince
   **■ Yakalamayı Bitir**. Elle eklemek için **+ Adım Ekle**.
5. Adımları **sürükleyerek sırala** (numaralı kartlar); Adım Ayarları'ndan düzenle;
   tek bir adımın koordinatı için **Tıklayarak konumu yakala** → tek tıkla.
   Adım Ekle menüsünde ve adım listesinin üstündeki şeritte her tipin **kısayolu** yazılıdır.
6. **▶ Önizle** ile dene, **● Kaydet** ile videoyu üret → **çıktı klasörüne** `sahneadı-tarih.mp4`.

## Proje yapısı

```
saloncepte_studio/
  app.py              # QApplication bootstrap
  models.py           # Scene / Step / Settings (pydantic)
  storage.py          # JSON kaydet/yükle
  permissions.py      # macOS izin kontrolü
  engine/
    easing.py         # tween eğrileri
    mouse.py          # yumuşak imleç + tıklama + scroll (pynput)
    keyboard.py       # yazma + kısayol
    recorder.py       # ffmpeg ekran kaydı (cross-OS)
    chrome.py         # Chrome tam ekran başlat
    picker.py         # global hotkey nokta yakalama
    player.py         # akış orkestrasyonu (QThread)
  ui/
    theme.py          # yumuşak koyu tema (QSS)
    main_window.py    # 3 kolonlu arayüz + çalıştırma çubuğu
    step_editor.py    # adım denetçisi (inline)
    step_row.py       # adım özet metinleri
```
```
scenes/        # sahne JSON'ları
recordings/    # varsayılan çıktı klasörü
```

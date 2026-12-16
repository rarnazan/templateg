# video2pdf 🎬 → 📄

Eğitim videosunu ver, içindeki **tüm adımları ve prompt'ları sırayla** dizen PDF rehberi alsın.
Örnek çıktı: [`examples/claude-ile-animasyonlar-yap.pdf`](examples/claude-ile-animasyonlar-yap.pdf)

## Nasıl çalışır

```
video ──► ses ──► Whisper (döküm, zaman damgalı)  ─┐
      └─► kareler (sahne değişimi + eşit aralık) ──┼─► Claude (meta prompt) ─► JSON ─► PDF
                                                   ┘
```

Prompt'lar videolarda çoğu zaman **ekranda yazılı** olduğu için Claude hem konuşmayı hem ekran görüntülerini okur.
Prompt metinleri harfi harfine, orijinal dilinde; başlıklar Türkçe.

## Kurulum (bir kere)

1. Repo → **Settings → Secrets and variables → Actions → New repository secret**
   - Ad: `ANTHROPIC_API_KEY`, değer: [console.anthropic.com](https://console.anthropic.com) anahtarın
2. (İsteğe bağlı) **Variables** sekmesinde `CLAUDE_MODEL` = `claude-opus-5-5` (daha isabetli, daha pahalı). Varsayılan `claude-sonnet-5-5`.

## Kullanım

**A) Link ile (önerilen)**
Actions → **Video → PDF** → *Run workflow* → video linkini yapıştır → Run.
Bitince PDF hem `output/` klasörüne kaydedilir hem de çalıştırma sayfasında *rehber-pdf* olarak indirilebilir.

> Not: YouTube bazen GitHub sunucularını engeller. O zaman B veya C'yi kullan.

**B) Dosya yükle**
Videoyu `inbox/` klasörüne yükle (GitHub sınırı 100 MB). Workflow kendiliğinden çalışır.

**C) Kendi bilgisayarında**
```bash
pip install -r requirements.txt      # ffmpeg de kurulu olmalı
export ANTHROPIC_API_KEY=sk-ant-...
python -m video2pdf.cli video.mp4 --lang tr
python -m video2pdf.cli "https://youtu.be/..." --note "Başlığı X yap"
```

**D) Claude Code ile**
Repoyu Claude Code'da aç ve "şu videodan PDF çıkar" de. `CLAUDE.md` gerisini anlatıyor
(API anahtarı olmadan da çalışır: Claude kareleri kendisi okur).

## Özelleştirme

| Ne | Nerede |
|---|---|
| Çıkarma kuralları (dil, uzunluk, yer tutucular) | `prompts/meta_prompt.md` |
| PDF görünümü (renk, font, kutular) | `video2pdf/render.py` |
| Kare sayısı / Whisper modeli | `--frames 60`, `--whisper medium` |
| Hazır JSON'dan sadece PDF bas | `python -m video2pdf.cli --from-json dosya.json` |

Fontlar: DejaVu (Türkçe karakter desteği, lisansı `fonts/` içinde).

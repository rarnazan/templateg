# video2pdf — Claude Code için talimat

Bu repo, bir eğitim videosundan "adım adım prompt rehberi" PDF'i üretir.

Kullanıcı bir video dosyası ya da linki verdiğinde:

1. `pip install -r requirements.txt` (ilk seferde) ve ffmpeg'in kurulu olduğunu kontrol et.
2. `python -m video2pdf.cli "<video yolu veya linki>"` çalıştır.
   - API anahtarı yoksa: dökümü (`media.transcribe`) ve kareleri (`media.extract_frames`) kendin çıkar,
     kareleri Read ile incele, `prompts/meta_prompt.md` kurallarına göre JSON'u kendin yaz ve
     `python -m video2pdf.cli --from-json output/<ad>.json` ile PDF'i bas.
3. PDF'i aç, prompt metinlerini ekran görüntüleriyle karşılaştır. Prompt'lar harfi harfine olmalı.
4. `output/` içindeki PDF yolunu kullanıcıya ver.

Biçim örneği: `examples/claude-animasyon.json` → `examples/claude-ile-animasyonlar-yap.pdf`.
PDF görünümü `video2pdf/render.py`, çıkarma kuralları `prompts/meta_prompt.md` içinde.

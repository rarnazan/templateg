"""Tek komut: video (dosya ya da link) → rehber PDF.

Örnek:
    python -m video2pdf.cli inbox/video.mp4
    python -m video2pdf.cli "https://www.youtube.com/watch?v=..."
    python -m video2pdf.cli --from-json examples/claude-animasyon.json   # sadece PDF bas
"""
import argparse
import json
from pathlib import Path

from . import media
from .render import render

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser(description="Eğitim videosundan prompt rehberi PDF'i üretir.")
    ap.add_argument("source", nargs="?", help="Video dosyası yolu ya da URL")
    ap.add_argument("--out", default=str(ROOT / "output"), help="Çıktı klasörü")
    ap.add_argument("--whisper", default="small", help="tiny|base|small|medium|large-v3")
    ap.add_argument("--lang", default=None, help="Konuşma dili (tr, en...). Boşsa otomatik")
    ap.add_argument("--frames", type=int, default=40, help="Claude'a gönderilecek en fazla kare")
    ap.add_argument("--note", default="", help="Claude'a ek talimat")
    ap.add_argument("--from-json", help="Hazır JSON'dan sadece PDF bas")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    if a.from_json:
        guide = json.loads(Path(a.from_json).read_text(encoding="utf-8"))
    else:
        if not a.source:
            ap.error("Video yolu ya da URL gerekli")
        from .extract import build_guide

        work = ROOT / ".work"
        src = a.source
        video = media.download(src, work) if src.startswith("http") else Path(src)

        print("→ Ses yazıya dökülüyor…")
        transcript = media.transcribe(video, a.whisper, a.lang)
        print("→ Ekran görüntüleri alınıyor…")
        frames = media.extract_frames(video, work / "frames", a.frames)
        print(f"→ Claude rehberi çıkarıyor ({len(frames)} kare)…")
        guide = build_guide(transcript, frames, extra_instructions=a.note)

        stem = media.slugify(guide.get("title", video.stem))
        (out / f"{stem}.transcript.txt").write_text(transcript, encoding="utf-8")
        (out / f"{stem}.json").write_text(json.dumps(guide, ensure_ascii=False, indent=2),
                                          encoding="utf-8")

    stem = media.slugify(guide.get("title", "rehber"))
    pdf = out / f"{stem}.pdf"
    render(guide, pdf)
    print(f"✓ PDF hazır: {pdf}")


if __name__ == "__main__":
    main()

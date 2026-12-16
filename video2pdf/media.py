"""Videoyu indirme, sesi yazıya dökme ve ekran görüntüsü alma."""
import json
import re
import subprocess
from pathlib import Path


def download(url: str, out_dir: Path) -> Path:
    """YouTube veya doğrudan link: yt-dlp ile indirir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    tmpl = str(out_dir / "source.%(ext)s")
    subprocess.run(
        ["yt-dlp", "-f", "bv*[height<=1080]+ba/b", "--merge-output-format", "mp4",
         "-o", tmpl, url],
        check=True,
    )
    return next(out_dir.glob("source.*"))


def duration_seconds(video: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "json", str(video)],
        check=True, capture_output=True, text=True,
    ).stdout
    return float(json.loads(out)["format"]["duration"])


def transcribe(video: Path, model_size: str = "small", language: str | None = None) -> str:
    """faster-whisper ile zaman damgalı döküm (API anahtarı gerekmez)."""
    from faster_whisper import WhisperModel

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, info = model.transcribe(str(video), language=language, vad_filter=True)
    lines = []
    for s in segments:
        m, sec = divmod(int(s.start), 60)
        lines.append(f"[{m:02d}:{sec:02d}] {s.text.strip()}")
    return "\n".join(lines)


def extract_frames(video: Path, out_dir: Path, max_frames: int = 40) -> list[Path]:
    """Sahne değişimlerinden kare alır; az çıkarsa eşit aralıkla tamamlar.

    Prompt'lar genelde ekranda yazılı durduğu için bu kareler asıl kaynaktır.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.glob("*.jpg"):
        f.unlink()

    # 1) Sahne değişimi (ekrana yeni metin/pencere gelince)
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(video),
         "-vf", "select='gt(scene,0.25)',scale=1280:-2", "-vsync", "vfr",
         "-q:v", "4", str(out_dir / "scene_%04d.jpg")],
        check=True,
    )
    frames = sorted(out_dir.glob("scene_*.jpg"))

    # 2) Ekran kaydı videolarında sahne değişimi az olur: eşit aralıklı kare ekle
    if len(frames) < max_frames // 2:
        dur = duration_seconds(video)
        step = max(dur / max_frames, 2.0)
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-i", str(video),
             "-vf", f"fps=1/{step:.2f},scale=1280:-2", "-q:v", "4",
             str(out_dir / "even_%04d.jpg")],
            check=True,
        )
        frames = sorted(out_dir.glob("*.jpg"))

    # Fazlaysa eşit aralıkla seyrelt
    if len(frames) > max_frames:
        idx = [round(i * (len(frames) - 1) / (max_frames - 1)) for i in range(max_frames)]
        keep = {frames[i] for i in idx}
        for f in frames:
            if f not in keep:
                f.unlink()
        frames = sorted(keep)
    return frames


def slugify(text: str) -> str:
    tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    text = re.sub(r"[^A-Za-z0-9]+", "-", text.translate(tr)).strip("-").lower()
    return text[:60] or "rehber"

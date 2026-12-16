"""Döküm + ekran görüntüleri → Claude → yapılandırılmış rehber (JSON)."""
import base64
import json
import os
import re
from pathlib import Path

PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "meta_prompt.md"
DEFAULT_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")


def _image_block(path: Path) -> dict:
    return {
        "type": "image",
        "source": {
            "type": "base64",
            "media_type": "image/jpeg",
            "data": base64.b64encode(path.read_bytes()).decode(),
        },
    }


def _parse_json(text: str) -> dict:
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    raw = m.group(1) if m else text[text.find("{"): text.rfind("}") + 1]
    return json.loads(raw)


def build_guide(transcript: str, frames: list[Path], model: str = DEFAULT_MODEL,
                extra_instructions: str = "") -> dict:
    import anthropic

    client = anthropic.Anthropic()  # ANTHROPIC_API_KEY ortam değişkeninden
    system = PROMPT_FILE.read_text(encoding="utf-8")

    content: list[dict] = [{"type": "text", "text": "## EKRAN GÖRÜNTÜLERİ (sırayla)"}]
    for i, f in enumerate(frames, 1):
        content.append({"type": "text", "text": f"Kare {i}: {f.name}"})
        content.append(_image_block(f))
    content.append({"type": "text", "text": "## KONUŞMA DÖKÜMÜ\n" + transcript})
    if extra_instructions:
        content.append({"type": "text", "text": "## EK TALİMAT\n" + extra_instructions})
    content.append({"type": "text", "text": "Şimdi şemaya uygun JSON'u döndür."})

    resp = client.messages.create(
        model=model,
        max_tokens=16000,
        system=system,
        messages=[{"role": "user", "content": content}],
    )
    text = "".join(b.text for b in resp.content if b.type == "text")
    return _parse_json(text)

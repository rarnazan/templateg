"""Rehber JSON'unu PDF'e basar (reportlab, Türkçe karakter destekli)."""
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"
ACCENT = colors.HexColor("#D9653B")
INK = colors.HexColor("#1F2328")
MUTED = colors.HexColor("#6B7280")
BOX = colors.HexColor("#F4F1EC")
LINE = colors.HexColor("#E4DED4")


def _register_fonts():
    pdfmetrics.registerFont(TTFont("Body", str(FONT_DIR / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("Body-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFont(TTFont("Body-Italic", str(FONT_DIR / "DejaVuSans-Oblique.ttf")))
    pdfmetrics.registerFont(TTFont("Mono", str(FONT_DIR / "DejaVuSansMono.ttf")))
    pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold",
                                  italic="Body-Italic", boldItalic="Body-Bold")


def _styles():
    s = {}
    s["title"] = ParagraphStyle("title", fontName="Body-Bold", fontSize=24, leading=29,
                                textColor=INK, spaceAfter=4)
    s["subtitle"] = ParagraphStyle("subtitle", fontName="Body-Italic", fontSize=10.5,
                                   leading=14, textColor=MUTED, spaceAfter=14)
    s["h"] = ParagraphStyle("h", fontName="Body-Bold", fontSize=15, leading=19,
                            textColor=INK, spaceBefore=14, spaceAfter=6)
    s["intro"] = ParagraphStyle("intro", fontName="Body", fontSize=10.5, leading=15,
                                textColor=INK, spaceAfter=6)
    s["label"] = ParagraphStyle("label", fontName="Body-Bold", fontSize=9.5, leading=12,
                                textColor=colors.white)
    s["hint"] = ParagraphStyle("hint", fontName="Body-Italic", fontSize=9, leading=12,
                               textColor=MUTED)
    s["prompt"] = ParagraphStyle("prompt", fontName="Body", fontSize=9.6, leading=13.6,
                                 textColor=INK, alignment=TA_LEFT)
    s["listtitle"] = ParagraphStyle("listtitle", fontName="Body-Bold", fontSize=10.5,
                                    leading=14, textColor=INK, spaceBefore=4, spaceAfter=4)
    s["item"] = ParagraphStyle("item", fontName="Body", fontSize=9.6, leading=13, textColor=INK)
    s["note"] = ParagraphStyle("note", fontName="Body-Italic", fontSize=9.5, leading=13,
                               textColor=MUTED, spaceBefore=2)
    s["footer"] = ParagraphStyle("footer", fontName="Body", fontSize=9.5, leading=13.5,
                                 textColor=MUTED, spaceBefore=18)
    return s


def _txt(t: str) -> str:
    return escape(t or "").replace("\n", "<br/>")


def _prompt_box(p: dict, s: dict, width: float):
    head = escape(p.get("label") or "PROMPT")
    if p.get("duration"):
        head += f'  <font name="Body" size="8.5">·  {escape(p["duration"])}</font>'
    rows = [[Paragraph(head, s["label"])]]
    if p.get("placeholder_hint"):
        rows.append([Paragraph(_txt(p["placeholder_hint"]), s["hint"])])
    rows.append([Paragraph(_txt(p.get("text", "")), s["prompt"])])
    t = Table(rows, colWidths=[width])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("BACKGROUND", (0, 1), (-1, -1), BOX),
        ("BOX", (0, 0), (-1, -1), 0.6, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, 0), 5),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 5),
        ("TOPPADDING", (0, 1), (-1, -1), 8),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 10),
    ]))
    t.splitByRow = 1
    return t


def _list_grid(lst: dict, s: dict, width: float):
    items = lst.get("items") or []
    cols = 3 if len(items) > 8 else (2 if len(items) > 3 else 1)
    per = -(-len(items) // cols)
    columns = [items[i * per:(i + 1) * per] for i in range(cols)]
    rows = []
    for r in range(per):
        rows.append([Paragraph("•  " + escape(c[r]), s["item"]) if r < len(c) else ""
                     for c in columns])
    t = Table(rows, colWidths=[width / cols] * cols)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 2),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    out = []
    if lst.get("title"):
        out.append(Paragraph(escape(lst["title"]), s["listtitle"]))
    out.append(t)
    return out


def render(guide: dict, out_path: Path):
    _register_fonts()
    s = _styles()
    doc = SimpleDocTemplate(str(out_path), pagesize=A4, leftMargin=20 * mm,
                            rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
                            title=guide.get("title", "Rehber"))
    width = doc.width
    story = [Paragraph(_txt(guide.get("title", "Rehber")), s["title"])]
    if guide.get("subtitle"):
        story.append(Paragraph(_txt(guide["subtitle"]), s["subtitle"]))

    for step in guide.get("steps", []):
        head = [Paragraph(_txt(step.get("heading", "")), s["h"])]
        if step.get("intro"):
            head.append(Paragraph(_txt(step["intro"]), s["intro"]))
        prompts = step.get("prompts") or []
        if prompts:  # başlık, ilk prompt'tan ayrı sayfada kalmasın
            story.append(KeepTogether(head + [_prompt_box(prompts[0], s, width)]))
            prompts = prompts[1:]
        else:
            story.extend(head)
        for p in prompts:
            # kutu sayfaya sığıyorsa başlığı metninden ayrı sayfada kalmasın
            story += [Spacer(1, 8), KeepTogether([_prompt_box(p, s, width)])]
        for lst in step.get("lists") or []:
            story += [Spacer(1, 6), KeepTogether(_list_grid(lst, s, width))]
        for n in step.get("notes") or []:
            story.append(Paragraph(_txt(n), s["note"]))

    if guide.get("footer"):
        story.append(Paragraph(_txt(guide["footer"]), s["footer"]))

    def page_no(canvas, d):
        canvas.setFont("Body", 8)
        canvas.setFillColor(MUTED)
        canvas.drawRightString(A4[0] - 20 * mm, 10 * mm, str(d.page))

    doc.build(story, onFirstPage=page_no, onLaterPages=page_no)


if __name__ == "__main__":
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    render(json.loads(src.read_text(encoding="utf-8")), dst)
    print(dst)

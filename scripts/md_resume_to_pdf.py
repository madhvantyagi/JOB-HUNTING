#!/usr/bin/env python3
"""Render resume Markdown to PDF: Cambria (Word default body), tight header, ~1.15 line spacing."""

from __future__ import annotations

import argparse
import html
import os
import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_RIGHT

_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
_BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")

# Line spacing ~1.15 (matches typical Word “multiple 1.15”)
LS = 1.15
BODY_LS = 1.2


def _leading(pt: float) -> float:
    return round(pt * LS, 2)


def _body_leading(pt: float) -> float:
    return round(pt * BODY_LS, 2)


# MadhvanTyagi.pdf embeds Cambria + Arial; body text in Word is overwhelmingly Cambria.
_CAMBRIA_WORD = "/Applications/Microsoft Word.app/Contents/Resources/DFonts"
_CAMBRIA_EXCEL = "/Applications/Microsoft Excel.app/Contents/Resources/DFonts"

_ARIAL_REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
_ARIAL_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

FONT = "Helvetica"
FONT_BOLD = "Helvetica-Bold"


def _register_cambria() -> bool:
    """Register Cambria from Microsoft Office app bundle (macOS)."""
    global FONT, FONT_BOLD
    for base in (_CAMBRIA_WORD, _CAMBRIA_EXCEL):
        ttc = os.path.join(base, "Cambria.ttc")
        bold = os.path.join(base, "Cambriab.ttf")
        if not (os.path.isfile(ttc) and os.path.isfile(bold)):
            continue
        try:
            pdfmetrics.registerFont(TTFont("ResumeCambria", ttc, subfontIndex=0))
            pdfmetrics.registerFont(TTFont("ResumeCambria-Bold", bold))
            pdfmetrics.registerFontFamily(
                "ResumeCambria",
                normal="ResumeCambria",
                bold="ResumeCambria-Bold",
                italic="ResumeCambria",
                boldItalic="ResumeCambria-Bold",
            )
            FONT = "ResumeCambria"
            FONT_BOLD = "ResumeCambria-Bold"
            return True
        except OSError:
            continue
    return False


def _register_arial_fallback() -> None:
    global FONT, FONT_BOLD
    if os.path.isfile(_ARIAL_REG) and os.path.isfile(_ARIAL_BOLD):
        try:
            pdfmetrics.registerFont(TTFont("ResumeArial", _ARIAL_REG))
            pdfmetrics.registerFont(TTFont("ResumeArial-Bold", _ARIAL_BOLD))
            pdfmetrics.registerFontFamily(
                "ResumeArial",
                normal="ResumeArial",
                bold="ResumeArial-Bold",
                italic="ResumeArial",
                boldItalic="ResumeArial-Bold",
            )
            FONT = "ResumeArial"
            FONT_BOLD = "ResumeArial-Bold"
        except OSError:
            pass


if not _register_cambria():
    _register_arial_fallback()

_DATE_RIGHT_RE = re.compile(
    r"""
    ^
    (?P<left>.+?)
    (?:\s{2,}|\u2003+)
    (?P<right>
        (?:
            (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)\s+\d{4}\s*[–-]\s*.+
          | \d{4}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)\s*[–-]\s*\d{4}\s+
                (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)
        )
    )
    $
    """,
    re.VERBOSE,
)

GREY = colors.HexColor("#6a6a6a")
MUTED = colors.HexColor("#4f4f4f")


def _inline_to_xml(line: str) -> str:
    # Replace fullwidth brackets (used decoratively around project links) with plain parens
    s = line.replace("［", "(").replace("］", ")")
    parts: list[str] = []
    pos = 0
    for m in _LINK_RE.finditer(s):
        parts.append(html.escape(s[pos : m.start()]))
        label = html.escape(m.group(1))
        url = html.escape(m.group(2), quote=True)
        parts.append(f'<a href="{url}" color="blue">{label}</a>')
        pos = m.end()
    parts.append(html.escape(s[pos:]))
    s = "".join(parts)
    out: list[str] = []
    pos = 0
    for m in _BOLD_RE.finditer(s):
        out.append(s[pos : m.start()])
        out.append(f"<b>{m.group(1)}</b>")
        pos = m.end()
    out.append(s[pos:])
    return "".join(out)


def _para_xml(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        return ""
    return _inline_to_xml(raw)


def split_title_and_date(line: str) -> tuple[str, str] | None:
    m = _DATE_RIGHT_RE.match(line.strip())
    if m:
        return m.group("left").strip(), m.group("right").strip()
    return None


def split_contact_row_address_email(line: str) -> tuple[str, str] | None:
    s = line.strip()
    m = re.search(r"\s+Email:\s*", s, flags=re.I)
    if m:
        return s[: m.start()].strip(), s[m.start() :].strip()
    return None


def split_contact_row_phone_leetcode(line: str) -> tuple[str, str] | None:
    s = line.strip()
    m = re.search(r"\s+leetcode:\s*", s, flags=re.I)
    if m:
        return s[: m.start()].strip(), s[m.start() :].strip()
    return None


def build_story(lines: list[str], page_width: float) -> list:
    styles = getSampleStyleSheet()

    # Name: minimal vertical gap (Word export is tight at top of page)
    name_style = ParagraphStyle(
        "Name",
        parent=styles["Normal"],
        fontName=FONT_BOLD,
        fontSize=15,
        leading=_leading(15),
        alignment=TA_LEFT,
        leftIndent=-5,
        spaceAfter=2,
        textColor=colors.black,
    )

    sz_contact = 9.0
    contact_left = ParagraphStyle(
        "ContactL",
        parent=styles["Normal"],
        fontName=FONT,
        fontSize=sz_contact,
        leading=_leading(sz_contact),
        alignment=TA_LEFT,
        spaceAfter=0,
        textColor=GREY,
    )
    contact_right = ParagraphStyle(
        "ContactR",
        parent=styles["Normal"],
        fontName=FONT,
        fontSize=sz_contact,
        leading=_leading(sz_contact),
        alignment=TA_RIGHT,
        spaceAfter=0,
        textColor=GREY,
    )

    # Section banners (EDUCATION, …): slightly larger than body with Word-like muted gray and 1.15 leading.
    sz_section = 11.0
    h2 = ParagraphStyle(
        "H2",
        parent=styles["Normal"],
        fontName=FONT_BOLD,
        fontSize=sz_section,
        leading=_leading(sz_section),
        alignment=TA_LEFT,
        spaceBefore=7,
        spaceAfter=1,
        keepWithNext=True,
        textColor=MUTED,
    )

    # Project names (###): slightly larger and darker than body text.
    sz_h3 = 10.8
    h3 = ParagraphStyle(
        "H3",
        parent=styles["Normal"],
        fontName=FONT_BOLD,
        fontSize=sz_h3,
        leading=_leading(sz_h3),
        spaceBefore=5,
        spaceAfter=1,
        keepWithNext=True,
        textColor=MUTED,
    )

    sz_body = 10.0
    body = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName=FONT,
        fontSize=sz_body,
        leading=_body_leading(sz_body),
        alignment=TA_JUSTIFY,
        spaceBefore=0,
        spaceAfter=3,
        textColor=colors.black,
    )

    skill_line = ParagraphStyle(
        "SkillLine",
        parent=body,
        fontName=FONT,
        fontSize=sz_body,
        leading=_body_leading(sz_body),
        textColor=GREY,
        spaceBefore=0,
        spaceAfter=2,
    )

    sz_title = 10.8
    title_left = ParagraphStyle(
        "TitleLeft",
        parent=body,
        fontName=FONT_BOLD,
        fontSize=sz_title,
        leading=_body_leading(sz_title),
        alignment=TA_LEFT,
        spaceAfter=1,
        keepWithNext=True,
        textColor=MUTED,
    )

    sz_date = 9.5
    date_right = ParagraphStyle(
        "DateRight",
        parent=body,
        fontName=FONT,
        fontSize=sz_date,
        leading=_body_leading(sz_date),
        alignment=TA_RIGHT,
        textColor=GREY,
        spaceAfter=0,
        keepWithNext=True,
    )

    bullet = ParagraphStyle(
        "Bullet",
        parent=body,
        leftIndent=14,
        firstLineIndent=-8,
        fontSize=sz_body,
        leading=_body_leading(sz_body),
        spaceAfter=2,
    )

    story: list = []
    i = 0
    last_was_heading = False

    while i < len(lines) and not lines[i].strip():
        i += 1
    if i >= len(lines) or not lines[i].strip().startswith("# "):
        raise ValueError("Expected first heading: # NAME")
    story.append(Paragraph(_para_xml(lines[i].strip()[2:].upper()), name_style))
    i += 1

    while i < len(lines) and not lines[i].strip():
        i += 1

    row1 = split_contact_row_address_email(lines[i]) if i < len(lines) else None
    row2 = None
    if i + 1 < len(lines):
        row2 = split_contact_row_phone_leetcode(lines[i + 1])

    contact_table_style = TableStyle(
        [
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ]
    )

    if row1:
        t1 = Table(
            [
                [
                    Paragraph(_para_xml(row1[0]), contact_left),
                    Paragraph(_para_xml(row1[1]), contact_right),
                ]
            ],
            colWidths=[page_width * 0.52, page_width * 0.48],
        )
        t1.setStyle(contact_table_style)
        story.append(t1)
        i += 1
    if row2:
        t2 = Table(
            [
                [
                    Paragraph(_para_xml(row2[0]), contact_left),
                    Paragraph(_para_xml(row2[1]), contact_right),
                ]
            ],
            colWidths=[page_width * 0.52, page_width * 0.48],
        )
        t2.setStyle(contact_table_style)
        story.append(t2)
        i += 1
    elif row1:
        pass
    else:
        while i < len(lines):
            s = lines[i].strip()
            if s.startswith("## "):
                break
            if s:
                story.append(Paragraph(_para_xml(s), contact_left))
            i += 1

    # Small gap before EDUCATION (avoid large white band under header)
    story.append(Spacer(1, 4))

    first_h2 = True
    pending_h2: list | None = None

    def flush_pending_h2() -> None:
        nonlocal pending_h2
        if pending_h2:
            story.append(KeepTogether(pending_h2))
            pending_h2 = None

    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped:
            # Skip spacer if the previous element was a heading to avoid double-gap
            if not last_was_heading:
                flush_pending_h2()
                story.append(Spacer(1, 2))
            i += 1
            continue

        last_was_heading = False

        if stripped.startswith("## "):
            flush_pending_h2()
            if first_h2:
                h2_use = ParagraphStyle(
                    "H2First",
                    parent=h2,
                    spaceBefore=0,
                    spaceAfter=0,
                )
                first_h2 = False
                pending_h2 = [Paragraph(_para_xml(stripped[3:].upper()), h2_use)]
            else:
                pending_h2 = [Paragraph(_para_xml(stripped[3:].upper()), h2)]
            last_was_heading = True
            i += 1
            continue

        if stripped.startswith("### "):
            flush_pending_h2()
            story.append(Paragraph(_para_xml(stripped[4:]), h3))
            last_was_heading = True
            i += 1
            continue

        if stripped.startswith("- "):
            inner = stripped[2:].strip()
            para = Paragraph("• " + _para_xml(inner), bullet)
            if pending_h2:
                pending_h2.append(para)
                flush_pending_h2()
            else:
                story.append(para)
            i += 1
            continue

        if stripped.startswith("Technical Skills:"):
            para = Paragraph(_para_xml(stripped), skill_line)
            if pending_h2:
                pending_h2.append(para)
                flush_pending_h2()
            else:
                story.append(para)
            i += 1
            continue

        pair = split_title_and_date(stripped)
        if pair:
            left_p, right_p = pair
            tt = Table(
                [
                    [
                        Paragraph(_para_xml(left_p), title_left),
                        Paragraph(_para_xml(right_p), date_right),
                    ]
                ],
                colWidths=[page_width * 0.62, page_width * 0.38],
            )
            tt.setStyle(
                TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                        ("TOPPADDING", (0, 0), (-1, -1), 0),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                    ]
                )
            )
            if pending_h2:
                pending_h2.append(tt)
                flush_pending_h2()
            else:
                story.append(tt)
            i += 1
            continue

        para = Paragraph(_para_xml(stripped), body)
        if pending_h2:
            pending_h2.append(para)
            flush_pending_h2()
        else:
            story.append(para)
        i += 1

    flush_pending_h2()
    return story


def md_resume_to_pdf(input_path: Path, output_path: Path) -> None:
    text = input_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    side_margin = 0.5 * inch
    page_width = letter[0] - 2 * side_margin

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        rightMargin=side_margin,
        leftMargin=side_margin,
        topMargin=0.45 * inch,
        bottomMargin=0.55 * inch,
    )
    story = build_story(lines, page_width)
    doc.build(story)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input_md", type=Path, help="Resume .md file")
    p.add_argument("output_pdf", type=Path, help="Output .pdf path")
    args = p.parse_args()
    if not args.input_md.is_file():
        print(f"Not found: {args.input_md}", file=sys.stderr)
        sys.exit(1)
    out_dir = args.output_pdf.parent
    if out_dir and str(out_dir) != ".":
        os.makedirs(out_dir, exist_ok=True)
    md_resume_to_pdf(args.input_md, args.output_pdf)
    print(f"Wrote {args.output_pdf} (font: {FONT})")


if __name__ == "__main__":
    main()

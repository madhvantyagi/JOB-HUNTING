#!/usr/bin/env python3
"""Render resume Markdown to PDF: Cambria (Word default body), tight header, ~1.15 line spacing."""

from __future__ import annotations

import argparse
import html
import os
import re
import sys
from pathlib import Path

# Override ReportLab config and temp directory env variables to prevent scanning system fonts and /tmp
try:
    import os
    local_scratch = "/Users/choclate/.gemini/antigravity-ide/scratch"
    os.environ["TMPDIR"] = local_scratch
    os.environ["TEMP"] = local_scratch
    os.environ["TMP"] = local_scratch
    
    import getpass
    getpass.getuser = lambda: "Madhvan Tyagi"
    os.getlogin = lambda: "Madhvan Tyagi"
    
    import reportlab.rl_config
    reportlab.rl_config.TTFSearchPath = [local_scratch]
    reportlab.rl_config.T1SearchPath = [local_scratch]
    reportlab.rl_config.CMapSearchPath = [local_scratch]
except Exception:
    pass

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from reportlab.lib.enums import TA_LEFT, TA_RIGHT

_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
_BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
_ITALIC_RE = re.compile(r"\*([^*]+)\*")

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
_CAMBRIA_LOCAL = "/Users/choclate/.gemini/antigravity-ide/scratch"

_ARIAL_REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
_ARIAL_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

FONT = "Helvetica"
FONT_BOLD = "Helvetica-Bold"


def _register_cambria() -> bool:
    """Register Cambria from Microsoft Office app bundle (macOS)."""
    global FONT, FONT_BOLD
    # Prioritize local scratch folder to avoid sandbox blocks
    for base in (_CAMBRIA_LOCAL, _CAMBRIA_WORD, _CAMBRIA_EXCEL):
        try:
            # Skip checking unpermitted directory paths if base is not local
            if base != _CAMBRIA_LOCAL and not os.path.exists(base):
                continue
        except Exception:
            continue
        ttc = os.path.join(base, "Cambria.ttc")
        bold = os.path.join(base, "Cambriab.ttf")
        try:
            if not (os.path.isfile(ttc) and os.path.isfile(bold)):
                continue
        except Exception:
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


if __name__ == "__main__":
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

GREY_HEX = "#6a6a6a"
GREY = colors.HexColor(GREY_HEX)
MUTED = colors.HexColor("#4f4f4f")
HR_COLOR = colors.HexColor("#b0b0b0")


class HRLine(Flowable):
    """A horizontal rule spanning the available width."""

    def __init__(self, width: float, thickness: float = 1.2, color=HR_COLOR, space_before: float = 2, space_after: float = 1):
        super().__init__()
        self.width = width
        self.thickness = thickness
        self.color = color
        self._space_before = space_before
        self._space_after = space_after
        self.height = thickness + space_before + space_after

    def wrap(self, aW, aH):
        self.width = aW
        return (aW, self.height)

    def draw(self):
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(self.thickness)
        y = self._space_after + self.thickness / 2
        self.canv.line(0, y, self.width, y)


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
    s = "".join(out)
    out = []
    pos = 0
    for m in _ITALIC_RE.finditer(s):
        if "<" in s[pos : m.start()] or ">" in s[pos : m.start()]:
            out.append(s[pos : m.end()])
            pos = m.end()
            continue
        out.append(s[pos : m.start()])
        out.append(f"<i>{m.group(1)}</i>")
        pos = m.end()
    out.append(s[pos:])
    return "".join(out)


def _para_xml(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        return ""
    return _inline_to_xml(raw)


def _muted_separator_bullets(xml_text: str) -> str:
    return xml_text.replace(" • ", f' <font color="{GREY_HEX}">•</font> ')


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
    if re.match(r"(?i)^leetcode:\s*", s):
        return "", s
    m = re.search(r"\s+leetcode:\s*", s, flags=re.I)
    if m:
        return s[: m.start()].strip(), s[m.start() :].strip()
    return None


def split_contact_row_linkedin(line: str) -> tuple[str, str] | None:
    s = line.strip()
    if re.match(r"(?i)^linkedin:\s*", s):
        return "", s
    return None


def split_contact_row_github(line: str) -> tuple[str, str] | None:
    s = line.strip()
    if re.match(r"(?i)^github:\s*", s):
        return "", s
    return None


def split_contact_row_portfolio(line: str) -> tuple[str, str] | None:
    s = line.strip()
    if re.match(r"(?i)^portfolio:\s*", s):
        return "", s
    return None


def contact_left_display(raw: str) -> str:
    """Strip labels so city/phone align with the name (same left edge as section titles)."""
    s = raw.strip()
    s = re.sub(r"(?i)^Address:\s*", "", s)
    s = re.sub(r"(?i)^Phone:\s*", "", s)
    return s.strip()


def inline_display_text(raw: str) -> str:
    """Return the visible text of a Markdown-formatted contact line."""
    return _LINK_RE.sub(lambda m: m.group(1), raw.strip())


def resume_two_column_widths(page_width: float) -> tuple[float, float]:
    """Split row widths whose sum equals page_width exactly (avoids float drift centering tables)."""
    w_left = page_width * 0.52
    return w_left, page_width - w_left


def build_resume_story(lines: list[str], page_width: float, compact: bool = False) -> list:
    styles = getSampleStyleSheet()

    # Name: minimal vertical gap (Word export is tight at top of page)
    name_style = ParagraphStyle(
        "Name",
        parent=styles["Normal"],
        fontName=FONT_BOLD,
        fontSize=15,
        leading=_leading(15),
        alignment=TA_LEFT,
        leftIndent=0,
        rightIndent=0,
        firstLineIndent=0,
        bulletIndent=0,
        spaceAfter=0,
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
        leftIndent=0,
        rightIndent=0,
        firstLineIndent=0,
        bulletIndent=0,
        spaceAfter=0,
        textColor=GREY,
    )
    contact_right = ParagraphStyle(
        "ContactR",
        parent=styles["Normal"],
        fontName=FONT,
        fontSize=sz_contact,
        leading=_leading(sz_contact),
        alignment=TA_LEFT,
        leftIndent=0,
        rightIndent=0,
        firstLineIndent=0,
        bulletIndent=0,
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
        leftIndent=0,
        rightIndent=0,
        firstLineIndent=0,
        bulletIndent=0,
        spaceBefore=2 if compact else 4,
        spaceAfter=1 if compact else 2,
        keepWithNext=True,
        textColor=MUTED,
    )

    sz_h3 = 10.5
    h3 = ParagraphStyle(
        "H3",
        parent=styles["Normal"],
        fontName=FONT_BOLD,
        fontSize=sz_h3,
        leading=_leading(sz_h3),
        leftIndent=0,
        rightIndent=0,
        firstLineIndent=0,
        bulletIndent=0,
        spaceBefore=2 if compact else 3,
        spaceAfter=0.5 if compact else 1,
        keepWithNext=True,
        textColor=colors.black,
    )

    sz_body = 10.0
    body = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName=FONT,
        fontSize=sz_body,
        leading=_body_leading(sz_body),
        alignment=TA_LEFT,
        leftIndent=0,
        rightIndent=0,
        firstLineIndent=0,
        bulletIndent=0,
        spaceBefore=0,
        spaceAfter=1 if compact else 2,
        textColor=colors.black,
    )

    skill_line = ParagraphStyle(
        "SkillLine",
        parent=body,
        fontName=FONT,
        fontSize=sz_body,
        leading=_body_leading(sz_body),
        leftIndent=0,
        rightIndent=0,
        firstLineIndent=0,
        bulletIndent=0,
        textColor=GREY,
        spaceBefore=0,
        spaceAfter=1,
    )

    sz_title = 10.5
    title_left = ParagraphStyle(
        "TitleLeft",
        parent=body,
        fontName=FONT_BOLD,
        fontSize=sz_title,
        leading=_body_leading(sz_title),
        alignment=TA_LEFT,
        leftIndent=0,
        rightIndent=0,
        firstLineIndent=0,
        bulletIndent=0,
        spaceAfter=1,
        keepWithNext=True,
        textColor=colors.black,
    )

    sz_date = 9.5
    date_right = ParagraphStyle(
        "DateRight",
        parent=body,
        fontName=FONT,
        fontSize=sz_date,
        leading=_body_leading(sz_date),
        alignment=TA_RIGHT,
        leftIndent=0,
        rightIndent=0,
        firstLineIndent=0,
        bulletIndent=0,
        textColor=GREY,
        spaceAfter=0,
        keepWithNext=True,
    )

    bullet = ParagraphStyle(
        "Bullet",
        parent=body,
        leftIndent=12,
        firstLineIndent=-12,
        alignment=TA_LEFT,
        rightIndent=0,
        bulletIndent=0,
        fontSize=sz_body,
        leading=_body_leading(sz_body),
        spaceAfter=1,
    )

    story: list = []
    i = 0
    last_was_heading = False

    while i < len(lines) and not lines[i].strip():
        i += 1
    if i >= len(lines) or not lines[i].strip().startswith("# "):
        raise ValueError("Expected first heading: # NAME")
    name_text = lines[i].strip()[2:].upper()
    i += 1

    subtitle_text_val: str | None = None
    j = i
    while j < len(lines) and not lines[j].strip():
        j += 1
    if j < len(lines) and lines[j].strip().lower().startswith("subtitle:"):
        subtitle_text_val = lines[j].strip()[len("subtitle:"):].strip()
        i = j + 1

    while i < len(lines) and not lines[i].strip():
        i += 1

    row1 = split_contact_row_address_email(lines[i]) if i < len(lines) else None
    row2 = None
    if i + 1 < len(lines):
        row2 = split_contact_row_phone_leetcode(lines[i + 1])
    row3 = None
    if i + 2 < len(lines):
        row3 = split_contact_row_linkedin(lines[i + 2])
    row4 = None
    if i + 3 < len(lines):
        row4 = split_contact_row_github(lines[i + 3])
    row5 = None
    if i + 4 < len(lines):
        row5 = split_contact_row_portfolio(lines[i + 4])

    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontName=FONT,
        fontSize=10.0,
        leading=_leading(15),
        alignment=TA_RIGHT,
        leftIndent=0,
        rightIndent=0,
        firstLineIndent=0,
        bulletIndent=0,
        spaceBefore=0,
        spaceAfter=0,
        textColor=MUTED,
    )

    header_table_style = TableStyle(
        [
            ("VALIGN", (0, 0), (-1, 0), "BOTTOM"),
            ("VALIGN", (0, 1), (-1, -1), "TOP"),
            ("ALIGN", (0, 0), (0, -1), "LEFT"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
            ("ALIGN", (1, 1), (1, -1), "LEFT"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 1),
        ]
    )
    colw_left, colw_right = resume_two_column_widths(page_width)
    colw = [colw_left, colw_right]

    if row1:
        right_link_values = [
            value
            for value in (
                row2[1] if row2 else None,
                row4[1] if row4 else None,
                row5[1] if row5 else None,
            )
            if value
        ]
        right_link_width = max(
            pdfmetrics.stringWidth(inline_display_text(value), FONT, sz_contact)
            for value in right_link_values
        )
        right_links = Table(
            [[Paragraph(_para_xml(value), contact_right)] for value in right_link_values],
            colWidths=[right_link_width],
            hAlign="RIGHT",
        )
        right_links.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                ]
            )
        )
        header_rows: list[list] = [
            [
                Paragraph(_para_xml(name_text), name_style),
                Paragraph(
                    _para_xml(subtitle_text_val) if subtitle_text_val else "",
                    subtitle_style,
                ),
            ],
            [
                Paragraph(_para_xml(contact_left_display(row1[0])), contact_left),
                right_links,
            ],
            [
                Paragraph(_para_xml(row1[1]), contact_left),
                "",
            ],
        ]
        i += 1
        if row2:
            i += 1
        if row3:
            header_rows.append(
                [
                    Paragraph(_para_xml(row3[1]), contact_left),
                    Paragraph("", contact_right),
                ]
            )
            i += 1
        if row4:
            i += 1
        if row5:
            i += 1
        ht = Table(header_rows, colWidths=colw, hAlign="LEFT")
        ht.setStyle(header_table_style)
        ht.setStyle(
            TableStyle(
                [
                    ("SPAN", (1, 1), (1, len(header_rows) - 1)),
                    ("VALIGN", (1, 1), (1, len(header_rows) - 1), "TOP"),
                    ("ALIGN", (1, 1), (1, len(header_rows) - 1), "RIGHT"),
                ]
            )
        )
        story.append(ht)
    else:
        if subtitle_text_val:
            single = Table(
                [[Paragraph(_para_xml(name_text), name_style),
                  Paragraph(_para_xml(subtitle_text_val), subtitle_style)]],
                colWidths=colw,
                hAlign="LEFT",
            )
            single.setStyle(header_table_style)
            story.append(single)
        else:
            story.append(Paragraph(_para_xml(name_text), name_style))
        while i < len(lines):
            s = lines[i].strip()
            if s.startswith("## "):
                break
            if s:
                story.append(Paragraph(_para_xml(s), contact_left))
            i += 1

    # Small gap before EDUCATION (avoid large white band under header)
    story.append(Spacer(1, 1 if compact else 2))

    first_h2 = True
    pending_h2: list | None = None
    current_h2: str | None = None

    def flush_pending_h2() -> None:
        nonlocal pending_h2
        if pending_h2:
            story.extend(pending_h2)
            pending_h2 = None

    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped:
            # Skip spacer if the previous element was a heading to avoid double-gap
            if not last_was_heading:
                flush_pending_h2()
                story.append(Spacer(1, 1 if compact else 2))
            i += 1
            continue

        last_was_heading = False

        if stripped == "---" or stripped == "***" or stripped == "___":
            flush_pending_h2()
            story.append(HRLine(page_width))
            i += 1
            continue

        if stripped.startswith("## "):
            flush_pending_h2()
            current_h2 = stripped[3:].strip().upper()
            if first_h2:
                h2_use = ParagraphStyle(
                    "H2First",
                    parent=h2,
                    spaceBefore=0,
                    spaceAfter=0,
                    leftIndent=0,
                    rightIndent=0,
                    firstLineIndent=0,
                    bulletIndent=0,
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
            content = _para_xml(inner)
            if current_h2 == "PROGRAMMING & SYSTEMS SKILLS":
                content = _muted_separator_bullets(content)
            para = Paragraph("• " + content, bullet)
            if pending_h2:
                pending_h2.append(para)
                flush_pending_h2()
            else:
                story.append(para)
            i += 1
            continue

        if stripped.startswith("Technical Skills:"):
            para_style = skill_line
        elif re.match(r"\*\*[^*]+\*\*:", stripped) or (
            stripped.startswith("**") and "|" in stripped
        ):
            para_style = body if current_h2 == "TECHNICAL SKILLS" else skill_line
        else:
            para_style = None

        if para_style is not None:
            para = Paragraph(_para_xml(stripped), para_style)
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
            tl, tr = resume_two_column_widths(page_width)
            tt = Table(
                [
                    [
                        Paragraph(_para_xml(left_p), title_left),
                        Paragraph(_para_xml(right_p), date_right),
                    ]
                ],
                colWidths=[tl, tr],
                hAlign="LEFT",
            )
            tt.setStyle(
                TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("ALIGN", (0, 0), (0, 0), "LEFT"),
                        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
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


def build_cover_letter_story(lines: list[str], page_width: float) -> list:
    styles = getSampleStyleSheet()

    name_style = ParagraphStyle(
        "CLName",
        parent=styles["Normal"],
        fontName=FONT_BOLD,
        fontSize=15,
        leading=_leading(15),
        alignment=TA_LEFT,
        spaceAfter=10,
        textColor=colors.black,
    )

    body = ParagraphStyle(
        "CLBody",
        parent=styles["Normal"],
        fontName=FONT,
        fontSize=11,
        leading=15,
        alignment=TA_LEFT,
        spaceBefore=0,
        spaceAfter=6,
        textColor=colors.black,
    )

    closing = ParagraphStyle(
        "CLClosing",
        parent=body,
        spaceAfter=2,
    )

    contact = ParagraphStyle(
        "CLContact",
        parent=styles["Normal"],
        fontName=FONT,
        fontSize=10,
        leading=_leading(10),
        alignment=TA_LEFT,
        spaceBefore=0,
        spaceAfter=1,
        textColor=GREY,
    )

    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i >= len(lines) or not lines[i].strip().startswith("# "):
        raise ValueError("Expected first heading: # NAME")

    story: list = [Paragraph(_para_xml(lines[i].strip()[2:]), name_style), Spacer(1, 6)]
    i += 1

    while i < len(lines) and not lines[i].strip():
        i += 1

    for raw in lines[i:]:
        stripped = raw.strip()
        if not stripped:
            story.append(Spacer(1, 6))
            continue

        style = body
        if stripped in {"Best,", "Sincerely,", "Regards,"}:
            style = closing
        elif stripped.startswith("Email:") or stripped.startswith("Phone:") or stripped.startswith("leetcode:"):
            style = contact

        story.append(Paragraph(_para_xml(stripped), style))

    return story


def md_resume_to_pdf(input_path: Path, output_path: Path, mode: str = "resume", compact: bool = False) -> None:
    text = input_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    side_margin = 0.5 * inch
    top_margin = 0.25 * inch if compact else 0.4 * inch
    bottom_margin = 0.25 * inch if compact else 0.4 * inch
    page_width = letter[0] - 2 * side_margin

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        rightMargin=side_margin,
        leftMargin=side_margin,
        topMargin=top_margin,
        bottomMargin=bottom_margin,
    )
    if mode == "cover-letter":
        story = build_cover_letter_story(lines, page_width)
    else:
        story = build_resume_story(lines, page_width, compact=compact)
    doc.build(story)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input_md", type=Path, help="Resume .md file")
    p.add_argument("output_pdf", type=Path, help="Output .pdf path")
    p.add_argument(
        "--mode",
        choices=("resume", "cover-letter"),
        default="resume",
        help="Rendering mode",
    )
    p.add_argument(
        "--compact",
        action="store_true",
        help="Tighter top/bottom margins for one-page resumes",
    )
    args = p.parse_args()
    if not args.input_md.is_file():
        print(f"Not found: {args.input_md}", file=sys.stderr)
        sys.exit(1)
    out_dir = args.output_pdf.parent
    if out_dir and str(out_dir) != ".":
        os.makedirs(out_dir, exist_ok=True)
    md_resume_to_pdf(args.input_md, args.output_pdf, mode=args.mode, compact=args.compact)
    print(f"Wrote {args.output_pdf} (font: {FONT})")


if __name__ == "__main__":
    main()

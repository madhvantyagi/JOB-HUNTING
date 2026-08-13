import os
import re
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

_CAMBRIA_WORD = "/Applications/Microsoft Word.app/Contents/Resources/DFonts"
_CAMBRIA_EXCEL = "/Applications/Microsoft Excel.app/Contents/Resources/DFonts"
_ARIAL_REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
_ARIAL_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

BODY_FONT = "Helvetica"
BODY_FONT_BOLD = "Helvetica-Bold"


def _register_cambria() -> bool:
    global BODY_FONT, BODY_FONT_BOLD
    for base in (_CAMBRIA_WORD, _CAMBRIA_EXCEL):
        ttc = os.path.join(base, "Cambria.ttc")
        bold = os.path.join(base, "Cambriab.ttf")
        if not (os.path.isfile(ttc) and os.path.isfile(bold)):
            continue
        try:
            pdfmetrics.registerFont(TTFont("CoverCambria", ttc, subfontIndex=0))
            pdfmetrics.registerFont(TTFont("CoverCambria-Bold", bold))
            pdfmetrics.registerFontFamily(
                "CoverCambria",
                normal="CoverCambria",
                bold="CoverCambria-Bold",
                italic="CoverCambria",
                boldItalic="CoverCambria-Bold",
            )
            BODY_FONT = "CoverCambria"
            BODY_FONT_BOLD = "CoverCambria-Bold"
            return True
        except OSError:
            continue
    return False


def _register_arial_fallback() -> None:
    global BODY_FONT, BODY_FONT_BOLD
    if os.path.isfile(_ARIAL_REG) and os.path.isfile(_ARIAL_BOLD):
        try:
            pdfmetrics.registerFont(TTFont("CoverArial", _ARIAL_REG))
            pdfmetrics.registerFont(TTFont("CoverArial-Bold", _ARIAL_BOLD))
            pdfmetrics.registerFontFamily(
                "CoverArial",
                normal="CoverArial",
                bold="CoverArial-Bold",
                italic="CoverArial",
                boldItalic="CoverArial-Bold",
            )
            BODY_FONT = "CoverArial"
            BODY_FONT_BOLD = "CoverArial-Bold"
        except OSError:
            pass


if not _register_cambria():
    _register_arial_fallback()

def markdown_to_pdf(input_file, output_file):
    if not os.path.exists(input_file):
        print(f"Error: File {input_file} not found.")
        return

    doc = SimpleDocTemplate(
        output_file,
        pagesize=LETTER,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=72
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='Justify', alignment=TA_JUSTIFY, leading=15, fontName=BODY_FONT, fontSize=12))
    styles.add(ParagraphStyle(name='Header', parent=styles['Normal'], fontName=BODY_FONT_BOLD, fontSize=12, spaceAfter=12))
    styles.add(ParagraphStyle(name='CoverTitle', alignment=1, fontName=BODY_FONT_BOLD, fontSize=14, spaceAfter=24, spaceBefore=0)) # 1 is Center

    story = []

    with open(input_file, 'r') as f:
        lines = f.readlines()

    # Logic: 
    # Line 1 -> Name (Large, Bold, Centered)
    # Line 2 -> Contact (Medium, Centered)
    # Rest -> Body (Justified, normal)
    
    for i, line in enumerate(lines):
        line = line.strip()
        if not line:
            story.append(Spacer(1, 12))
            continue
            
        if i == 0:
            # Name
            story.append(Paragraph(line, styles['CoverTitle']))
        elif i == 1:
            # Contact Info
            # Create a custom style for contact info if not exists, or use a modified Normal
            if 'ContactInfo' not in styles:
                styles.add(ParagraphStyle(name='ContactInfo', parent=styles['Normal'], alignment=1, fontName=BODY_FONT, fontSize=10, spaceAfter=24))
            story.append(Paragraph(line, styles['ContactInfo']))
            story.append(Spacer(1, 12)) # Extra space after header
        else:
            # Body text
            story.append(Paragraph(line, styles['Justify']))

    try:
        doc.build(story)
        print(f"Successfully created PDF: {output_file}")
    except Exception as e:
        print(f"Error creating PDF: {e}")

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Convert Markdown cover letter to PDF.")
    parser.add_argument("input_path", help="Path to the input Markdown file")
    parser.add_argument("output_path", help="Path to the output PDF file")
    
    args = parser.parse_args()
    
    # Ensure output directory exists
    out_dir = os.path.dirname(os.path.abspath(args.output_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    
    markdown_to_pdf(args.input_path, args.output_path)

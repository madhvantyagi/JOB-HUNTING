import os
import re
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT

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
    styles.add(ParagraphStyle(name='Justify', alignment=TA_JUSTIFY, leading=15, fontName='Times-Roman', fontSize=12))
    styles.add(ParagraphStyle(name='Header', parent=styles['Normal'], fontName='Times-Bold', fontSize=12, spaceAfter=12))
    styles.add(ParagraphStyle(name='CoverTitle', alignment=1, fontName='Times-Bold', fontSize=14, spaceAfter=24, spaceBefore=0)) # 1 is Center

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
                styles.add(ParagraphStyle(name='ContactInfo', parent=styles['Normal'], alignment=1, fontSize=10, spaceAfter=24))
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

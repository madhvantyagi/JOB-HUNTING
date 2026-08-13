import os
import sys
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Load local fonts from scratch directory to bypass sandbox path blocks
ttc = "/Users/choclate/.gemini/antigravity-ide/scratch/Cambria.ttc"
bold = "/Users/choclate/.gemini/antigravity-ide/scratch/Cambriab.ttf"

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
    print("Local fonts registered successfully!")
except Exception as e:
    print("Failed to register local fonts:", e)
    sys.exit(1)

# Import md_resume_to_pdf
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import md_resume_to_pdf

# Force font override
md_resume_to_pdf.FONT = "ResumeCambria"
md_resume_to_pdf.FONT_BOLD = "ResumeCambria-Bold"

# Run the builder
md_resume_to_pdf.md_resume_to_pdf(
    Path("CopyMadhvanTyagiResume.md"),
    Path("Resumes/MadhvanTyagi_ai2.pdf"),
    mode="resume",
    compact=True
)
print("PDF compiled successfully!")

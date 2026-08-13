import sys

# Override ReportLab config to prevent scanning system fonts
try:
    import reportlab
    reportlab.rl_config.TTFSearchPath = ["/Users/choclate/.gemini/antigravity-ide/scratch"]
    print("Overrode TTFSearchPath:", reportlab.rl_config.TTFSearchPath)
except Exception as e:
    print("Failed to override reportlab config:", e)

from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

doc = SimpleDocTemplate("test_output.pdf", pagesize=letter)
styles = getSampleStyleSheet()
story = [
    Paragraph("Hello World from ReportLab in Sandbox!", styles["Normal"]),
    Spacer(1, 10)
]
doc.build(story)
print("PDF built successfully without scanning system fonts!")

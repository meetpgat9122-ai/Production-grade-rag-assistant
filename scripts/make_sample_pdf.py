"""Render data/source/kestrel_sdk_guide.md to data/docs/kestrel_sdk_guide.pdf (needs reportlab).

The repository already contains the PDF; this script only shows how it was made.
"""
import re
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

src = Path("data/source/kestrel_sdk_guide.md").read_text().split("\n\n")
styles = getSampleStyleSheet()
story = []
for block in src:
    block = block.strip()
    if block.startswith("# "):
        story.append(Paragraph(block[2:], styles["Title"]))
    elif block.startswith("## "):
        story.append(Paragraph(block[3:], styles["Heading2"]))
    else:
        for line in block.splitlines():
            story.append(Paragraph(re.sub(r"<", "&lt;", line), styles["BodyText"]))
    story.append(Spacer(1, 6))
SimpleDocTemplate("data/docs/kestrel_sdk_guide.pdf", pagesize=A4, title="Kestrel SDK Programming Guide").build(story)
print("wrote data/docs/kestrel_sdk_guide.pdf")

"""Writes templates/cv.docx, a plain one-column CV that application systems can read.

Run it once: `uv run python scripts/make_cv_template.py`. After that, open the file in Word or
LibreOffice and change fonts and spacing there. Keep every {{ ... }} and {%p ... %} as it is.
"""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

TARGET = Path(__file__).parent.parent / "templates" / "cv.docx"

# Arial exists on Windows and has an exact twin (Liberation Sans) in LibreOffice on Linux,
# so the CV has the same number of pages on both.
FONT = "Arial"

BODY = [
    ("Title", "{{ name }}"),
    ("Normal", "{{ contact }}"),
    ("Normal", "{%p for section in sections %}"),
    ("Normal", '{%p if section == "skills" %}'),
    ("Heading 1", "{{ headings.skills }}"),
    ("Normal", "{{ skills }}"),
    ("Normal", "{%p elif entries[section] %}"),
    ("Heading 1", "{{ headings[section] }}"),
    ("Normal", "{%p for entry in entries[section] %}"),
    ("Heading 2", "{{ entry.title }}, {{ entry.org }}\t{{ entry.dates }}"),
    ("Normal", "{%p for bullet in entry.bullets %}"),
    ("List Bullet", "{{ bullet }}"),
    ("Normal", "{%p endfor %}"),
    ("Normal", "{%p endfor %}"),
    ("Normal", "{%p endif %}"),
    ("Normal", "{%p endfor %}"),
]


def style(document, name: str, size: float, *, bold: bool, before: float, after: float) -> None:
    chosen = document.styles[name]
    chosen.font.name = FONT
    chosen.font.size = Pt(size)
    chosen.font.bold = bold
    chosen.font.italic = False
    chosen.font.color.rgb = RGBColor(0, 0, 0)
    fonts = chosen.element.get_or_add_rPr().get_or_add_rFonts()
    for theme in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        fonts.attrib.pop(qn(f"w:{theme}"), None)
    for script in ("ascii", "hAnsi", "cs", "eastAsia"):
        fonts.set(qn(f"w:{script}"), FONT)
    chosen.paragraph_format.space_before = Pt(before)
    chosen.paragraph_format.space_after = Pt(after)
    chosen.paragraph_format.line_spacing = 1.05


def underline_heading(document) -> None:
    border = OxmlElement("w:pBdr")
    line = OxmlElement("w:bottom")
    for key, value in {"val": "single", "sz": "6", "space": "1", "color": "808080"}.items():
        line.set(qn(f"w:{key}"), value)
    border.append(line)
    document.styles["Heading 1"].element.get_or_add_pPr().append(border)


def main() -> None:
    document = Document()
    page = document.sections[0]
    page.page_width, page.page_height = Cm(21), Cm(29.7)
    page.left_margin = page.right_margin = Cm(2)
    page.top_margin = page.bottom_margin = Cm(1.6)

    style(document, "Normal", 11, bold=False, before=0, after=3)
    style(document, "Title", 20, bold=True, before=0, after=2)
    style(document, "Heading 1", 12, bold=True, before=9, after=4)
    style(document, "Heading 2", 11, bold=True, before=3, after=1)
    style(document, "List Bullet", 11, bold=False, before=0, after=1)
    title = document.styles["Title"].element.get_or_add_pPr()
    for old in title.findall(qn("w:pBdr")):
        title.remove(old)
    underline_heading(document)
    document.styles["Heading 2"].paragraph_format.tab_stops.add_tab_stop(
        Cm(17), WD_TAB_ALIGNMENT.RIGHT
    )

    for name, text in BODY:
        document.add_paragraph(text, style=name)
    TARGET.parent.mkdir(exist_ok=True)
    document.save(TARGET)
    print(f"Wrote {TARGET}")


if __name__ == "__main__":
    main()

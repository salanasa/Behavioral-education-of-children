#!/usr/bin/env python3
"""Build Word (.docx) files from the Markdown sources.

Usage:
    python3 build/build_docx.py            # the book and the planning dossier
    python3 build/build_docx.py book       # the manuscript only
    python3 build/build_docx.py planning   # plan, contents, style guide and sources

Requires pandoc and python-docx. Output goes to output/.
"""
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
FONT = "Simplified Arabic"

TARGETS = {
    "book": {
        "title": "التربية السلوكية للأبناء",
        "files": sorted((ROOT / "manuscript").glob("*.md")),
        "out": "الكتاب-مسودة.docx",
    },
    "planning": {
        "title": "ملف التخطيط لمشروع الكتاب",
        "files": [
            ROOT / "docs/plan.md",
            ROOT / "docs/gap-analysis.md",
            ROOT / "docs/detailed-toc.md",
            ROOT / "docs/style-guide.md",
            ROOT / "docs/section-template.md",
            ROOT / "docs/verification-protocol.md",
            ROOT / "docs/real-examples-policy.md",
            ROOT / "sources/islamic.md",
            ROOT / "sources/scientific.md",
            ROOT / "sources/databases.md",
            ROOT / "sources/verification-log.md",
        ],
        "out": "ملف-التخطيط.docx",
    },
}


def run_pandoc(files, title, dest):
    cmd = [
        "pandoc", *map(str, files),
        "--from", "markdown+pipe_tables+footnotes",
        "--to", "docx",
        "--metadata", f"title={title}",
        "--metadata", "lang=ar-IQ",
        "--metadata", "dir=rtl",
        "--toc", "--toc-depth=2",
        "-o", str(dest),
    ]
    subprocess.run(cmd, check=True)


def set_rtl(p_or_run_pr, tag):
    el = p_or_run_pr.find(qn(tag))
    if el is None:
        el = OxmlElement(tag)
        p_or_run_pr.append(el)
    return el


def make_rtl(path):
    doc = Document(str(path))
    # Default font for Latin and complex scripts (Arabic).
    for style in doc.styles:
        if style.type != 1:  # paragraph styles only
            continue
        style.font.name = FONT
        rpr = style.element.get_or_add_rPr()
        fonts = rpr.find(qn("w:rFonts"))
        if fonts is None:
            fonts = OxmlElement("w:rFonts")
            rpr.append(fonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs"):
            fonts.set(qn(attr), FONT)
        if style.name in ("Normal", "Body Text", "First Paragraph", "Compact"):
            style.font.size = Pt(14)
            sz = set_rtl(rpr, "w:szCs")
            sz.set(qn("w:val"), "28")

    def fix_paragraph(p):
        ppr = p._p.get_or_add_pPr()
        set_rtl(ppr, "w:bidi")
        jc = ppr.find(qn("w:jc"))
        if jc is None:
            jc = OxmlElement("w:jc")
            ppr.append(jc)
        jc.set(qn("w:val"), "both")
        for r in p.runs:
            set_rtl(r._r.get_or_add_rPr(), "w:rtl")

    for p in doc.paragraphs:
        fix_paragraph(p)
    for table in doc.tables:
        tblpr = table._tbl.tblPr
        set_rtl(tblpr, "w:bidiVisual")
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    fix_paragraph(p)
    for section in doc.sections:
        set_rtl(section._sectPr, "w:bidi")
    doc.save(str(path))


def build(name):
    spec = TARGETS[name]
    OUT.mkdir(exist_ok=True)
    dest = OUT / spec["out"]
    run_pandoc(spec["files"], spec["title"], dest)
    make_rtl(dest)
    print(f"built {dest.relative_to(ROOT)}")


if __name__ == "__main__":
    names = sys.argv[1:] or list(TARGETS)
    for n in names:
        build(n)

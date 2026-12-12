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
FONT = "Arial"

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


def run_pandoc(files, title, dest, book=False):
    cmd = [
        "pandoc", *map(str, files),
        "--from", "markdown+pipe_tables+footnotes",
        "--to", "docx",
        "--metadata", "lang=ar-IQ",
        "--metadata", "dir=rtl",
        *(["--metadata", f"title={title}", "--toc", "--toc-depth=2"] if not book else []),
        "-o", str(dest),
    ]
    subprocess.run(cmd, check=True)


def set_rtl(p_or_run_pr, tag):
    el = p_or_run_pr.find(qn(tag))
    if el is None:
        el = OxmlElement(tag)
        p_or_run_pr.append(el)
    return el


import re
import zipfile
import shutil
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
LATIN = re.compile(r"[A-Za-z]")


def first_strong(text):
    """'ar' or 'en' by the first strong letter, else None."""
    for ch in text:
        if ARABIC.match(ch):
            return "ar"
        if LATIN.match(ch):
            return "en"
    return None


def paragraph_direction(p):
    text = "".join(r.text for r in p.runs)
    return first_strong(text) or "ar"


def set_run_rtl(run):
    """Mark the run RTL only if it holds Arabic; Latin runs stay LTR."""
    rpr = run._r.get_or_add_rPr()
    el = rpr.find(qn("w:rtl"))
    if ARABIC.search(run.text):
        if el is None:
            rpr.append(OxmlElement("w:rtl"))
    elif el is not None:
        rpr.remove(el)


HEADING_SIZES = {"Heading 1": 22, "Heading 2": 18, "Heading 3": 16, "Heading 4": 14,
                 "Heading 5": 14, "Title": 34, "Subtitle": 20, "Author": 18,
                 "TOC Heading": 22, "Dedication": 18}
CENTERED = {"Title", "Subtitle", "Author", "Dedication", "Title Page Data", "TOC Heading"}
BLACK_STYLES = {"Heading 1", "Heading 2", "Heading 3", "Heading 4", "Heading 5", "Heading 6",
                "Title", "Subtitle", "Author", "TOC Heading", "Dedication"}


def _set_fonts(rpr):
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for attr in list(fonts.attrib):
        if "Theme" in attr or attr.endswith("}hint"):
            del fonts.attrib[attr]
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(attr), FONT)


def _set_black(style):
    rpr = style.element.get_or_add_rPr()
    for el in rpr.findall(qn("w:color")):
        rpr.remove(el)
    c = OxmlElement("w:color")
    c.set(qn("w:val"), "000000")
    rpr.append(c)


def style_fonts(doc):
    # document defaults (they carry the theme fonts in pandoc's reference document)
    dd = doc.styles.element.find(qn("w:docDefaults"))
    if dd is not None:
        rpr = dd.find(".//" + qn("w:rPr"))
        if rpr is not None:
            _set_fonts(rpr)
    for style in doc.styles:
        if style.type not in (1, 2):  # paragraph and character styles
            continue
        style.font.name = FONT
        _set_fonts(style.element.get_or_add_rPr())
        name = style.name
        if style.type == 1 and name in ("Normal", "Body Text", "First Paragraph", "Compact"):
            style.font.size = Pt(14)
            sz = set_rtl(style.element.get_or_add_rPr(), "w:szCs")
            sz.set(qn("w:val"), "28")
        if name in BLACK_STYLES:
            _set_black(style)
            style.font.bold = True
            style.font.italic = False
            if name in HEADING_SIZES:
                pt = HEADING_SIZES[name]
                style.font.size = Pt(pt)
                sz = set_rtl(style.element.get_or_add_rPr(), "w:szCs")
                sz.set(qn("w:val"), str(pt * 2))
            if name.startswith("Heading"):
                pf = style.paragraph_format
                pf.space_before = Pt(24 if name == "Heading 1" else 16)
                pf.space_after = Pt(10)
                pf.keep_with_next = True
                if name == "Heading 1":
                    pf.page_break_before = True
        if name == "Footnote Text":
            style.font.size = Pt(9)
            sz = set_rtl(style.element.get_or_add_rPr(), "w:szCs")
            sz.set(qn("w:val"), "18")
            pf = style.paragraph_format
            pf.space_before = Pt(0)
            pf.space_after = Pt(1)
            pf.line_spacing = 1.0
        if name == "Footnote Reference":
            style.font.size = Pt(9)
        if name in ("Hyperlink",):
            _set_black(style)
        if name in CENTERED and style.type == 1:
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            style.paragraph_format.space_after = Pt(14)


def fix_paragraph(p, align="both"):
    ppr = p._p.get_or_add_pPr()
    jc = ppr.find(qn("w:jc"))
    if jc is None:
        jc = OxmlElement("w:jc")
        ppr.append(jc)
    if p.style is not None and p.style.name in CENTERED:
        set_rtl(ppr, "w:bidi")
        jc.set(qn("w:val"), "center")
    elif paragraph_direction(p) == "en":
        bidi = ppr.find(qn("w:bidi"))
        if bidi is not None:
            ppr.remove(bidi)
        jc.set(qn("w:val"), "left")
    else:
        set_rtl(ppr, "w:bidi")
        jc.set(qn("w:val"), align)
    for r in p.runs:
        set_run_rtl(r)


def style_table(table):
    tblpr = table._tbl.tblPr
    set_rtl(tblpr, "w:bidiVisual")
    # full-width table
    w = tblpr.find(qn("w:tblW"))
    if w is None:
        w = OxmlElement("w:tblW")
        tblpr.append(w)
    w.set(qn("w:type"), "pct")
    w.set(qn("w:w"), "5000")
    # borders on every edge and between rows/columns
    old = tblpr.find(qn("w:tblBorders"))
    if old is not None:
        tblpr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "6")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "808080")
        borders.append(el)
    tblpr.append(borders)
    # cell margins
    old = tblpr.find(qn("w:tblCellMar"))
    if old is not None:
        tblpr.remove(old)
    mar = OxmlElement("w:tblCellMar")
    for edge, val in (("top", "60"), ("left", "100"), ("bottom", "60"), ("right", "100")):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:w"), val)
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblpr.append(mar)
    for ri, row in enumerate(table.rows):
        for cell in row.cells:
            tcpr = cell._tc.get_or_add_tcPr()
            if ri == 0:
                shd = tcpr.find(qn("w:shd"))
                if shd is None:
                    shd = OxmlElement("w:shd")
                    tcpr.append(shd)
                shd.set(qn("w:val"), "clear")
                shd.set(qn("w:color"), "auto")
                shd.set(qn("w:fill"), "E7E6E6")
            for p in cell.paragraphs:
                fix_paragraph(p, align="left")
                for r in p.runs:
                    r.font.size = Pt(12)
                    if ri == 0:
                        r.font.bold = True
        # never split a row across two pages
        trpr0 = row._tr.get_or_add_trPr()
        if trpr0.find(qn("w:cantSplit")) is None:
            trpr0.append(OxmlElement("w:cantSplit"))
        # repeat header row across pages
        if ri == 0:
            trpr = row._tr.get_or_add_trPr()
            th = OxmlElement("w:tblHeader")
            trpr.append(th)


def fix_footnotes(path):
    """Direction and size inside word/footnotes.xml (python-docx cannot reach it)."""
    tmp = str(path) + ".tmp"
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/footnotes.xml":
                root = etree.fromstring(data)
                ns = {"w": W_NS}
                q = lambda t: "{%s}%s" % (W_NS, t)
                for p in root.iterfind(".//w:p", ns):
                    runs = p.findall(".//w:r", ns)
                    text = "".join(t.text or "" for t in p.iterfind(".//w:t", ns))
                    direction = first_strong(text) or "ar"
                    ppr = p.find("w:pPr", ns)
                    if ppr is None:
                        ppr = etree.SubElement(p, q("pPr"))
                        p.remove(ppr)
                        p.insert(0, ppr)
                    for tag in ("bidi", "jc"):
                        el = ppr.find("w:" + tag, ns)
                        if el is not None:
                            ppr.remove(el)
                    if direction == "ar":
                        etree.SubElement(ppr, q("bidi"))
                        jc = etree.SubElement(ppr, q("jc"))
                        jc.set(q("val"), "both")
                    else:
                        jc = etree.SubElement(ppr, q("jc"))
                        jc.set(q("val"), "left")
                    for r in runs:
                        t = "".join(x.text or "" for x in r.iterfind("w:t", ns))
                        rpr = r.find("w:rPr", ns)
                        if rpr is None:
                            rpr = etree.Element(q("rPr"))
                            r.insert(0, rpr)
                        rtl = rpr.find("w:rtl", ns)
                        if ARABIC.search(t):
                            if rtl is None:
                                etree.SubElement(rpr, q("rtl"))
                        elif rtl is not None:
                            rpr.remove(rtl)
                data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
            zout.writestr(item, data)
    shutil.move(tmp, path)


def make_rtl(path):
    doc = Document(str(path))
    style_fonts(doc)
    for p in doc.paragraphs:
        fix_paragraph(p)
    for table in doc.tables:
        style_table(table)
    for section in doc.sections:
        set_rtl(section._sectPr, "w:bidi")
    doc.save(str(path))
    fix_footnotes(path)


def add_cover(path):
    """Full-bleed cover page (own 6x9in section, zero margins) before everything else."""
    from docx import Document
    from docx.shared import Inches
    from docx.oxml import parse_xml
    doc = Document(str(path))
    body = doc.element.body
    first = body[0]
    par = doc.add_paragraph()           # appended at end, then moved to the start
    body.remove(par._p)
    body.insert(0, par._p)
    par.paragraph_format.space_before = 0
    par.paragraph_format.space_after = 0
    par.add_run().add_picture(str(ROOT / "assets" / "cover.png"), width=Inches(6), height=Inches(9))
    sect = parse_xml(
        f'<w:sectPr xmlns:w="{W_NS}"><w:type w:val="nextPage"/>'
        '<w:pgSz w:w="8640" w:h="12960"/>'
        '<w:pgMar w:top="0" w:right="0" w:bottom="0" w:left="0" w:header="0" w:footer="0" w:gutter="0"/>'
        '</w:sectPr>')
    par._p.get_or_add_pPr().append(sect)
    # page numbers: centred PAGE field in the footer of the main section (no number on the cover)
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    footer = doc.sections[-1].footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for typ, txt in (("begin", None), (None, " PAGE "), ("end", None)):
        r = fp.add_run()
        r.font.name = "Arial"
        r.font.size = Pt(10)
        if typ:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), typ)
            r._r.append(fc)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = txt
            r._r.append(it)
    doc.save(str(path))


def build(name):
    spec = TARGETS[name]
    if name == "book":
        subprocess.run([sys.executable, str(ROOT / "build" / "lint_manuscript.py")], check=True)
    OUT.mkdir(exist_ok=True)
    dest = OUT / spec["out"]
    run_pandoc(spec["files"], spec["title"], dest, book=(name == "book"))
    make_rtl(dest)
    if name == "book":
        add_cover(dest)
        subprocess.run([sys.executable, str(ROOT / "build" / "fill_toc.py"), str(dest)], check=True)
    print(f"built {dest.relative_to(ROOT)}")


if __name__ == "__main__":
    names = sys.argv[1:] or list(TARGETS)
    for n in names:
        build(n)

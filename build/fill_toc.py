"""Fill the TOC field with cached entries (titles + page numbers) taken from a PDF render."""
import copy, re, subprocess, sys, tempfile
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
DOCX = Path(sys.argv[1])


def pdf_outline(docx):
    import pypdf
    out = Path(tempfile.mkdtemp())
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(out), str(docx)],
                   check=True, capture_output=True, timeout=400)
    r = pypdf.PdfReader(str(out / (docx.stem + ".pdf")))
    last_text = max(i + 1 for i, pg in enumerate(r.pages) if len((pg.extract_text() or "").strip()) > 3)
    items = []

    def walk(o):
        for x in o:
            if isinstance(x, list):
                walk(x)
            else:
                items.append((x.title.strip(), min(r.get_destination_page_number(x) + 1, last_text)))
    walk(r.outline)
    return items


def entry(text, page, level):
    ind = 0 if level == 1 else 400
    bold = "<w:b/><w:bCs/>" if level == 1 else ""
    xml = (f'<w:p xmlns:w="{W}"><w:pPr><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9000"/></w:tabs>'
           f'<w:spacing w:before="{80 if level==1 else 0}" w:after="40"/><w:ind w:right="{ind}"/><w:bidi/></w:pPr>'
           f'<w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>{bold}<w:rtl/></w:rPr><w:t xml:space="preserve">{text}</w:t></w:r>'
           f'<w:r><w:tab/></w:r><w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>{bold}</w:rPr><w:t>{page}</w:t></w:r></w:p>')
    return etree.fromstring(xml)


def build(doc, heads, pages):
    body = doc.element.body
    sdt = body.find(qn("w:sdt"))
    content = sdt.find(qn("w:sdtContent"))
    for ch in list(content):
        content.remove(ch)
    p0 = etree.fromstring(f'<w:p xmlns:w="{W}"><w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r>'
                          f'<w:r><w:instrText xml:space="preserve">TOC \\o "1-2" \\h \\z \\u</w:instrText></w:r>'
                          f'<w:r><w:fldChar w:fldCharType="separate"/></w:r></w:p>')
    content.append(p0)
    for (lvl, text), pg in zip(heads, pages):
        content.append(entry(text.replace("&", "&amp;").replace("<", "&lt;"), pg, lvl))
    content.append(etree.fromstring(f'<w:p xmlns:w="{W}"><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'))


def main():
    doc = Document(str(DOCX))
    heads = [(1 if p.style.name == "Heading 1" else 2, p.text.strip())
             for p in doc.paragraphs if p.style.name in ("Heading 1", "Heading 2") and p.text.strip()]
    pages = ["0"] * len(heads)
    for _ in range(2):
        build(doc, heads, pages)
        doc.save(str(DOCX))
        items = pdf_outline(DOCX)
        cur = 0
        new = []
        for lvl, text in heads:
            pg = None
            for k in range(cur, len(items)):
                if items[k][0] == text:
                    pg = items[k][1]
                    cur = k + 1
                    break
            if pg is None:
                print("MISSING:", text)
                pg = new[-1] if new else 1
            new.append(str(pg))
        pages = new
    build(doc, heads, pages)
    doc.save(str(DOCX))
    print("toc entries:", len(heads), "first:", pages[:5], "last:", pages[-3:])


main()

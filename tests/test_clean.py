import zipfile

import pytest
from pypdf import PdfReader, PdfWriter

from esmond_metadata_cleaner import clean_file, inspect_file

CORE = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<dc:title>Masterproef Jan Peeters</dc:title><dc:creator>Jan Peeters</dc:creator><cp:lastModifiedBy>Prof. Example</cp:lastModifiedBy><cp:revision>42</cp:revision>
<dcterms:created xsi:type="dcterms:W3CDTF">2026-01-01T00:00:00Z</dcterms:created></cp:coreProperties>"""
APP = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Company>Example University</Company><Template>Normal.dotm</Template><Pages>3</Pages></Properties>"""
DOC = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>
<w:p><w:ins w:id="1" w:author="Jan Peeters" w:date="2026-01-02T00:00:00Z"><w:r><w:t>Hallo</w:t></w:r></w:ins></w:p></w:body></w:document>"""
COMMENTS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:comments xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:comment w:id="0" w:author="Prof. Example" w:initials="PE"><w:p><w:r><w:t>Goed</w:t></w:r></w:p></w:comment></w:comments>"""
TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Override PartName="/word/people.xml" ContentType="x"/><Override PartName="/word/document.xml" ContentType="y"/></Types>"""


@pytest.fixture
def docx(tmp_path):
    p = tmp_path / "thesis.docx"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("[Content_Types].xml", TYPES)
        z.writestr("docProps/core.xml", CORE)
        z.writestr("docProps/app.xml", APP)
        z.writestr("word/document.xml", DOC)
        z.writestr("word/comments.xml", COMMENTS)
        z.writestr("word/people.xml", '<w15:people xmlns:w15="x"><w15:person w15:author="Prof. Example"/></w15:people>')
    return p


@pytest.fixture
def pdf(tmp_path):
    p = tmp_path / "thesis.pdf"
    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    w.add_metadata({"/Author": "Jan Peeters", "/Title": "Masterproef", "/Creator": "Word for Example University"})
    with open(p, "wb") as fh:
        w.write(fh)
    return p


def _all_text(path):
    with zipfile.ZipFile(path) as z:
        return b"".join(z.read(n) for n in z.namelist())


def test_docx_check_finds_names(docx):
    found = inspect_file(docx)
    assert found["creator"] == "Jan Peeters" and found["Company"] == "Example University"
    assert "Prof. Example" in found["comment and revision authors"]


def test_docx_clean_removes_names_keeps_text(docx):
    out, changes = clean_file(docx)
    assert out.name == "thesis.clean.docx" and changes
    blob = _all_text(out)
    for name in (b"Jan Peeters", b"Prof. Example", b"Example University", b"PE\"", b"Normal.dotm"):
        assert name not in blob, name
    assert b"Hallo" in blob and b"Goed" in blob, "text stays"
    with zipfile.ZipFile(out) as z:
        assert "word/people.xml" not in z.namelist()
        assert b"people.xml" not in z.read("[Content_Types].xml")
    assert inspect_file(out) == {"comment and revision authors": "Author"}
    assert docx.exists() and b"Jan Peeters" in _all_text(docx), "original untouched"


def test_pdf_clean(pdf):
    assert inspect_file(pdf)["Author"] == "Jan Peeters"
    out, changes = clean_file(pdf)
    r = PdfReader(str(out))
    assert not (r.metadata or {}).get("/Author") and len(r.pages) == 1
    assert b"Jan Peeters" not in out.read_bytes()
    assert inspect_file(out) == {} or set(inspect_file(out)) <= {"Producer"}


def test_other_types_refused(tmp_path):
    p = tmp_path / "a.txt"
    p.write_text("x")
    with pytest.raises(ValueError):
        clean_file(p)

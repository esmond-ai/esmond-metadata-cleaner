"""Remove identifying metadata from .docx and .pdf files.

What is removed
- .docx: document properties (author, last modified by, company, manager, title,
  subject, keywords, description, category, revision, template, custom properties),
  author names and initials on comments and tracked changes, and the list of people
  who edited the file (word/people.xml). The text of the document is not changed.
- .pdf: the document information dictionary (Author, Creator, Producer, Title,
  Subject, Keywords, dates) and the XMP metadata stream. Page content is not changed.

What is NOT removed
- Names, student numbers or institutions written in the text itself. Read your
  file before you share it.
- Tracked changes and comments themselves (only the names on them). Accept or
  reject changes and delete comments in Word first if you do not want to share them.
"""

from __future__ import annotations

import re
import shutil
import tempfile
import zipfile
from pathlib import Path

ANONYMOUS = "Author"

# docProps/core.xml and docProps/app.xml: fields that are emptied.
_CORE_FIELDS = (
    "dc:creator", "cp:lastModifiedBy", "dc:title", "dc:subject", "cp:keywords",
    "dc:description", "cp:category", "cp:contentStatus", "cp:revision", "cp:lastPrinted",
    "dc:identifier", "dc:language", "cp:version",
)
_APP_FIELDS = ("Company", "Manager", "Template", "HyperlinkBase")

# Parts that carry author attributes on comments and tracked changes.
_AUTHOR_PARTS = re.compile(r"^word/(document|comments|commentsExtended|commentsIds|commentsExtensible|footnotes|endnotes|header\d*|footer\d*)\.xml$")
_AUTHOR_ATTR = re.compile(rb'\b(w:author|w:initials|w15:author|w16cex:author)="[^"]*"')
# word/people.xml lists everyone who commented or tracked changes.
_DROP_PARTS = {"word/people.xml", "docProps/custom.xml"}


def _empty_xml_fields(xml: bytes, fields: tuple[str, ...]) -> bytes:
    for field in fields:
        tag = re.escape(field)
        xml = re.sub(rb"<" + tag.encode() + rb"(\s[^>]*)?>.*?</" + tag.encode() + rb">",
                     lambda m: b"<" + field.encode() + (m.group(1) or b"") + b"></" + field.encode() + b">",
                     xml, flags=re.S)
    return xml


def _drop_custom_references(name: str, data: bytes) -> bytes:
    """Remove references to the dropped parts from [Content_Types].xml and _rels/.rels."""
    if name == "[Content_Types].xml":
        data = re.sub(rb'<Override[^>]*PartName="/(word/people\.xml|docProps/custom\.xml)"[^>]*/>', b"", data)
    elif name in ("_rels/.rels", "word/_rels/document.xml.rels"):
        data = re.sub(rb'<Relationship[^>]*Target="(/?docProps/custom\.xml|people\.xml)"[^>]*/>', b"", data)
    return data


def clean_docx(src: str | Path, dst: str | Path) -> list[str]:
    """Write a cleaned copy of src to dst. Returns a list of what was changed."""
    src, dst = Path(src), Path(dst)
    changes: list[str] = []
    with zipfile.ZipFile(src) as zin:
        tmp = Path(tempfile.mkstemp(suffix=".docx")[1])
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                name = item.filename
                if name in _DROP_PARTS:
                    changes.append(f"removed {name}")
                    continue
                data = zin.read(name)
                new = data
                if name == "docProps/core.xml":
                    new = _empty_xml_fields(data, _CORE_FIELDS)
                elif name == "docProps/app.xml":
                    new = _empty_xml_fields(data, _APP_FIELDS)
                elif _AUTHOR_PARTS.match(name):
                    new = _AUTHOR_ATTR.sub(lambda m: m.group(1) + b'="' + (b"A" if b"initials" in m.group(1) else ANONYMOUS.encode()) + b'"', data)
                new = _drop_custom_references(name, new)
                if new != data:
                    changes.append(f"cleaned {name}")
                item.date_time = (1980, 1, 1, 0, 0, 0)
                zout.writestr(item, new)
    shutil.move(str(tmp), dst)
    return changes


def clean_pdf(src: str | Path, dst: str | Path) -> list[str]:
    """Write a cleaned copy of src to dst. Returns a list of what was changed."""
    from pypdf import PdfReader, PdfWriter

    reader = PdfReader(str(src))
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    changes: list[str] = []
    info = reader.metadata or {}
    if info:
        changes.append("removed document information (" + ", ".join(sorted(k.lstrip("/") for k in info.keys())) + ")")
    if "/Metadata" in reader.trailer["/Root"]:
        changes.append("removed XMP metadata")
    writer._info = None  # no Info dictionary in the output
    if "/Metadata" in writer._root_object:
        del writer._root_object["/Metadata"]
    with open(dst, "wb") as fh:
        writer.write(fh)
    return changes


def clean_file(src: str | Path, dst: str | Path | None = None) -> tuple[Path, list[str]]:
    src = Path(src)
    if dst is None:
        dst = src.with_name(f"{src.stem}.clean{src.suffix}")
    suffix = src.suffix.lower()
    if suffix == ".docx":
        return Path(dst), clean_docx(src, dst)
    if suffix == ".pdf":
        return Path(dst), clean_pdf(src, dst)
    raise ValueError(f"unsupported file type: {src.suffix} (use .docx or .pdf)")


def inspect_file(src: str | Path) -> dict[str, str]:
    """Show the identifying metadata in a file, without changing it."""
    src = Path(src)
    found: dict[str, str] = {}
    if src.suffix.lower() == ".docx":
        with zipfile.ZipFile(src) as z:
            names = set(z.namelist())
            for part, fields in (("docProps/core.xml", _CORE_FIELDS), ("docProps/app.xml", _APP_FIELDS)):
                if part in names:
                    xml = z.read(part).decode("utf-8", "replace")
                    for f in fields:
                        m = re.search(rf"<{re.escape(f)}(?:\s[^>]*)?>(.*?)</{re.escape(f)}>", xml, re.S)
                        if m and m.group(1).strip():
                            found[f.split(":")[-1]] = m.group(1).strip()
            authors: set[str] = set()
            for n in names:
                if _AUTHOR_PARTS.match(n):
                    for m in re.finditer(rb'\bw:author="([^"]*)"', z.read(n)):
                        authors.add(m.group(1).decode("utf-8", "replace"))
            if authors:
                found["comment and revision authors"] = ", ".join(sorted(authors))
            for p in _DROP_PARTS & names:
                found[p] = "present"
    elif src.suffix.lower() == ".pdf":
        from pypdf import PdfReader

        r = PdfReader(str(src))
        for k, v in (r.metadata or {}).items():
            if str(v).strip():
                found[k.lstrip("/")] = str(v)
        if "/Metadata" in r.trailer["/Root"]:
            found["XMP metadata"] = "present"
    else:
        raise ValueError(f"unsupported file type: {src.suffix} (use .docx or .pdf)")
    return found

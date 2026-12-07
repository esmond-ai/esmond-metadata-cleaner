"""Esmond Metadata Cleaner: remove author, institution and editing history from
.docx and .pdf files before you upload or share them.

Made by Esmond (https://www.esmondreview.com), academic review for theses and papers.
"""

__version__ = "1.0.0"

from .clean import clean_docx, clean_pdf, clean_file, inspect_file  # noqa: F401

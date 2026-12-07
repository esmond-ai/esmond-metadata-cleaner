# Esmond Metadata Cleaner

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24929785.svg)](https://doi.org/10.5281/zenodo.24929785)

Remove your name, your institution and the editing history from a `.docx` or `.pdf` file before you share it.

When you save a thesis or paper, Word and most PDF tools store hidden data in the file: who wrote it, who edited it last, the company or university licence, the names on comments and tracked changes. Anyone who receives the file can read it. This small tool writes a clean copy, on your own computer. Nothing is uploaded.

Made by [Esmond](https://www.esmondreview.com), academic review for theses and papers.

## Install

```bash
pip install git+https://github.com/esmond-ai/esmond-metadata-cleaner
```

Python 3.9 or newer.

## Use

See what is in a file, without changing it:

```bash
esmond-clean --check thesis.docx
```

Write a clean copy (`thesis.clean.docx`, next to the original; the original is not changed):

```bash
esmond-clean thesis.docx paper.pdf
```

From Python:

```python
from esmond_metadata_cleaner import clean_file, inspect_file

print(inspect_file("thesis.docx"))
clean_file("thesis.docx")
```

## What is removed

| File | Removed | Kept |
|---|---|---|
| `.docx` | author, last modified by, company, manager, title, subject, keywords, description, category, revision number, template, custom properties; author names and initials on comments and tracked changes; the list of people who edited the file | all text, comments and tracked changes themselves |
| `.pdf` | document information (Author, Creator, Producer, Title, Subject, Keywords, dates) and XMP metadata | all pages |

## What is not removed

- Names, student numbers or institutions **in the text itself**: on the title page, in the acknowledgements, in headers. Read your file before you share it.
- Comments and tracked changes. Only the names on them are replaced. Accept or reject the changes and delete the comments in Word first if you do not want to share them.

To remove names and student numbers from the text, Esmond has a free browser tool that runs on your own computer: [tekst anonimiseren](https://www.esmond.nl/tekst-anonimiseren/) (Dutch) and [anonimizzare la tesi](https://www.esmondtesi.it/anonimizzare-tesi/) (Italian).

## About Esmond

Esmond reads your thesis or paper and tells you what to fix before you hand it in: comments on passages in your text and a report with what to tackle first. It evaluates; it does not write for you. [esmondreview.com](https://www.esmondreview.com) · [esmond.be](https://www.esmond.be) · [esmond.nl](https://www.esmond.nl)

---

**Nederlands.** Haal je naam, je instelling en de bewerkingsgeschiedenis uit een Word- of PDF-bestand voor je het deelt. Het programma maakt een schone kopie op je eigen computer; er wordt niets geüpload. Namen in de tekst zelf blijven staan: lees je bestand na voor je het deelt.

## License

MIT, © 2026 Ramirez BV (Esmond).

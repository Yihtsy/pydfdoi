# pydfdoi

`pydfdoi` is a small Python package for DOI-aware PDF cleanup and local EPUB
citation extraction. It writes DOI-related PDF metadata and renames academic
PDF/EPUB files from their available citation data.

Author: Yihtsy <yihtsy@outlook.com>

## Features

- Extract DOI values from existing PDF metadata and the first pages of text.
- Write DOI-only metadata without scanning for ISBNs.
- Write format-specific ISBN fields only after Crossref identifies a DOI as a
  complete book.
- Set `/Title` to the file name for metadata-only cleanup.
- Configure PDFs to open on the first page.
- Ask PDF viewers to show the file name in the title bar.
- Query Crossref metadata for DOI records.
- Rename journal article PDFs as `Author et al. Year Title.pdf`.
- Extract embedded journal EPUB authors, formal publication year, DOI, main
  title, and subtitle without a network request, then rename the EPUB with the
  same citation convention.
- Align PDF page labels with paginated Crossref component metadata.
- Add `01_`, `02_`, ... filename prefixes to a selected batch of journal
  articles by sorting their DOI/Crossref page metadata.
- Capture journal DOI metadata, book DOI metadata, or general DOI metadata.
- Extract format-specific ISBN-13 values and an explicit © copyright year
  from book front matter.
- Look up common publisher abbreviations and DOI prefixes.
- Install optional Windows context-menu and SendTo shortcuts.
- Copy selected PDFs to `D:\临时发书` and set their `/Owner` metadata through an Owner prompt.
- Copy native annotations from one PDF to corresponding pages in another PDF
  while preserving both input files.

## Package Name

The project uses one consistent package name:

- PyPI distribution: `pydfdoi`
- Python import: `pydfdoi`
- Console command: `pydfdoi`
- Compatibility command: `pdfdoi`

This avoids the common mismatch where a package is installed with a hyphenated
name but imported with an underscore.

## Installation

After the package is published to PyPI:

```powershell
python -m pip install pydfdoi
```

For local development from a cloned repository:

```powershell
C:\Users\yezi_\AppData\Local\Programs\Python\Python314\python.exe -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
python -m pip install -e ".[dev]"
```

Editable installation means changes under `src\pydfdoi` are immediately used by
the command line and tests. Do not develop directly inside Python's
`site-packages`; keep the source in a normal project folder and use editable
installation.

## Command Line

Update DOI metadata only:

```powershell
pydfdoi --mode doi-metadata-only "D:\path\paper.pdf"
```

This fast path writes `/doi`, `/doiURL`, `/Title`, opens the PDF on its first
page, and asks the viewer to show the file name. It never scans for ISBNs.

Rename one or more PDFs from Crossref citation metadata:

```powershell
pydfdoi --mode rename "D:\path\paper1.pdf" "D:\path\paper2.pdf"
```

The rename mode only changes the filename. For complete books, it uses the first explicit © copyright year found in the front matter and falls back to the Crossref year when none is found. It does not write DOI, ISBN, title,
or viewer metadata.

Rename a journal EPUB entirely from its embedded metadata:

```powershell
pydfdoi --mode epub-rename "D:\path\article.epub"
```

This reads the structured author family names, formal `datePublished` year,
title/subtitle, journal, and DOI from the EPUB. It does not call Crossref or a
publisher webpage. For the observed Taylor & Francis layout it reads
`EPUB/xhtml/index.xhtml` once and scans only the required structured tags,
without building a full document tree; XML/container/OPF parsing is a lazy
fallback. The general `--mode rename` also auto-detects `.epub` files.

Copy all native annotations from one PDF to a matching target PDF:

```powershell
pydfdoi --mode annotation-copy `
  "D:\path\annotated-source.pdf" `
  "D:\path\clean-target.pdf"
```

The source and target must have equal page counts and matching CropBox,
rotation, and UserUnit values on every corresponding page. The default output
is `clean-target - annotations.pdf`; neither input is overwritten. Use
`--output-pdf` to choose another new output path. Existing target annotations
are retained, so repeated copies are not automatically deduplicated.

Typical uses include moving reading notes from an online-first article PDF to
its final published version when the layout has not changed, or migrating
ebook notes from a lower-quality assembled PDF to a cleaner replacement PDF.
It is especially useful for readers who want a tidy, consistent, near-perfect
local library without losing highlights, underlines, notes, or text boxes.

For a book, update DOI metadata and scan for ISBNs only after the DOI's
Crossref type is `book`, `edited-book`, `monograph`, or `reference-book`:

```powershell
pydfdoi --mode book-metadata "D:\path\book.pdf"
```

`metadata-only` remains a compatibility alias for `book-metadata`.

Scan more pages for DOI text:

```powershell
pydfdoi --mode doi-metadata-only --max-pages 5 "D:\path\paper.pdf"
```

The command-line default is 20 pages, which is friendlier to ebooks whose DOI
often appears on the title or copyright pages rather than the first page.

Preview actions without writing changes:

```powershell
pydfdoi --mode rename --dry-run "D:\path\paper.pdf"
```

Print JSON output:

```powershell
pydfdoi --mode doi-metadata-only --json "D:\path\paper.pdf"
```

Write DOI metadata and align PDF page labels with a paginated Crossref record:

```powershell
pydfdoi --mode page-labels "D:\path\article.pdf"
```

This mode performs the DOI-only metadata update and does not scan or write
ISBN fields. It then looks up the DOI in Crossref and aligns PDF page labels when
`page` is a conventional range such as `10-12`. Component-level works such as
`journal-article`, `proceedings-article`, `book-chapter`, `book-section`, and
`reference-entry` are supported. Whole-publication containers such as a book,
edited book, monograph, journal issue/volume, or complete proceedings are
skipped. Article-number records and ambiguous page values are also skipped.

To change only the PDF page labels without updating DOI, ISBN, copyright,
title, or viewer metadata, use:

```powershell
pydfdoi --mode page-labels-only "D:\path\article.pdf"
```

A single platform-generated page before the article is labeled `cover page`.
Multiple front-matter pages use `Frontmatter-1`, `Frontmatter-2`, and so on;
extra pages after the article use `Endmatter` or `Endmatter-1`,
`Endmatter-2`, and so on. The default placement is `auto`, which searches
extracted PDF text for the article page numbers or DOI. You can choose a fixed
placement when needed:

```powershell
pydfdoi --mode page-labels --extra-placement auto "D:\path\article.pdf"
pydfdoi --mode page-labels --extra-placement front "D:\path\article.pdf"
pydfdoi --mode page-labels --extra-placement back "D:\path\article.pdf"
pydfdoi --mode page-labels --extra-placement split "D:\path\article.pdf"
```

The former generic prefix behavior remains available as an explicit override:

```powershell
pydfdoi --mode page-labels --skipped-label-prefix "nonarticle-" "D:\path\article.pdf"
```

Add sequential prefixes to a batch of journal article PDFs by sorting a printed
page range from the first-page header, falling back to Crossref `page` metadata:

```powershell
pydfdoi --mode page-prefixes "D:\path\article1.pdf" "D:\path\article2.pdf"
```

These two page-prefix modes also accept a folder path. All PDF files directly
inside that folder are processed as one batch; subfolders are not searched:

```powershell
pydfdoi --mode page-prefixes "D:\path\journal-issue"
```

To run the old two-step notebook workflow in one command, first rename selected
files from citation metadata and then add the sorted page prefixes:

```powershell
pydfdoi --mode rename-page-prefixes "D:\path\article1.pdf" "D:\path\article2.pdf"
```

The page-prefix workflow also accepts `--page-number` for the PDF page index to
scan for printed page information and `--forced-year` for old batches that need
an explicit year override. Automatic printed-page matching is limited to the
header area of the selected page so page ranges in references are not used for
sorting.

If no file is passed, the command opens a file picker.

## Python API

### Extracting and updating PDF metadata

Public function prefixes describe their side effects:

- `extract_*`: read PDF data and return it without changing the file;
- `update_*`: write changes to a PDF;
- `fetch_*`: query a remote service such as Crossref;
- `process_*`: run a complete CLI/right-click workflow.

Use `extract_pdf_metadata()` for the guarded DOI and book-metadata read
workflow. Use `update_pdf_metadata()` to write the same guarded result:

```python
from pydfdoi import extract_pdf_metadata, update_pdf_metadata

detected = extract_pdf_metadata("book.pdf", max_pages=20)
updated = update_pdf_metadata("book.pdf", max_pages=20)
```

The update function:

- writes `/doi` and `/doiURL`;
- queries Crossref after finding the DOI;
- scans and writes `/isbn_hardcover`, `/isbn_paperback`, `/isbn_ebook`,
  `/isbn_pdf`, and `/isbn_epub` only for complete book types;
- sets `/Title` to the file name without `.pdf`;
- configures the PDF to open on the first page;
- does not rename the file.

Copyright-year detection is read-only. Access it through
`extract_book_metadata(...).copyright_year` or
`extract_pdf_metadata(...).copyright_year`; neither `update_pdf_metadata()` nor
`write_pdf_metadata()` persists it as a PDF metadata field.

`extract_pdf_metadata()` queries Crossref before scanning ISBN pages. Call the
explicit book-only `extract_book_metadata()` helper when the caller has already
established independently that the PDF is a book and wants a direct front-matter
scan.

Use `capture_and_write_doi_metadata()` when ISBN data must not be searched or
written. It only captures DOI text/metadata and writes DOI fields, title, and
viewer settings.

### Rename by citation

```python
from pathlib import Path

from pydfdoi import extract_doi, rename_by_citation

path = Path("paper.pdf")
doi = extract_doi(path)
if doi:
    renamed_path = rename_by_citation(path, doi)
```

For a journal EPUB, use the local extractor and workflow:

```python
from pydfdoi import extract_epub_metadata, process_epub_rename

metadata = extract_epub_metadata("article.epub")
print(metadata.citation_author)
print(metadata.published_year)
print(metadata.main_title, metadata.subtitle)

result = process_epub_rename("article.epub")
```

The publication year comes from the article's structured `datePublished`
field. A year embedded in the DOI and the EPUB package modification timestamp
are deliberately not treated as publication years.

### Copying PDF annotations

```python
from pydfdoi import (
    extract_pdf_annotation_copy_info,
    update_pdf_annotations,
)

info = extract_pdf_annotation_copy_info("annotated.pdf", "clean.pdf")
print(info.source_annotation_count)

report = update_pdf_annotations(
    "annotated.pdf",
    "clean.pdf",
    "clean - annotations.pdf",
)
print(report.annotations_copied)
```

The output retains native, editable annotation objects and appearance streams.
PDF links and form widgets are also `/Annots` objects and are copied when
present. Redaction annotations are copied as marks but are not applied.
Producing a new PDF can invalidate digital signatures, and copying between
different layouts is deliberately rejected instead of guessing a coordinate
transformation.

### Batch article ordering

`process_page_prefixes()` is the package version of the old
`handytool.pdf.batch_rename_by_page()` helper. It reads a printed first-page
range when available, otherwise extracts the DOI and queries Crossref, then
sorts by the article's first page or article number and renames the files with
`01_`, `02_`, ... prefixes.

```python
from pydfdoi import batch_rename_by_page, process_page_prefixes

results = process_page_prefixes(["article1.pdf", "article2.pdf"])
ok = batch_rename_by_page(["article1.pdf", "article2.pdf"], forced_year=2024)
```

### Journal, book, and general DOI metadata extraction

```python
from pydfdoi import (
    extract_book_doi_metadata,
    extract_doi_metadata,
    extract_journal_doi_metadata,
)

journal = extract_journal_doi_metadata("article.pdf")
book = extract_book_doi_metadata("book.pdf")
any_work = extract_doi_metadata("unknown.pdf")
```

- `extract_journal_doi_metadata()` accepts Crossref journal-like work types.
- `extract_book_doi_metadata()` accepts Crossref book-like work types.
- `extract_doi_metadata()` is the general DOI metadata entry point.

These functions first read the DOI from the PDF and, by default, query Crossref
to enrich and classify the result. Pass `query_crossref=False` for PDF-only
operation.

`extract_book_doi_metadata()` scans more pages by default than the journal helper because
books often put DOI information on title, copyright, or series pages rather than
the first page. Its default is 20 pages:

```python
book = extract_book_doi_metadata("book.pdf")
book = extract_book_doi_metadata("book.pdf", max_pages=30)
book = extract_book_doi_metadata("book.pdf", strict_type=True)
```

Book capture keeps hardcover, paperback, generic ebook, PDF, and EPUB ISBNs in
separate fields. ISBNs are checksum-validated and formatted with the official
ISBN allocation ranges:

```python
from pydfdoi import extract_book_metadata

front_matter = extract_book_metadata("book.pdf", max_pages=20)
print(front_matter.isbn_hardcover)  # 978-1-032-73189-6
print(front_matter.isbn_paperback)  # 978-1-032-73186-5
print(front_matter.isbn_ebook)      # 978-1-003-42712-4
print(front_matter.isbn_pdf)
print(front_matter.isbn_epub)
print(front_matter.copyright_year)
```

`copyright_year` is only populated from a year following the `©` symbol.
Publication-history lines such as `First edition published ... 2021` are not
treated as copyright evidence. `isbn_records` retains every distinct observed
ISBN/format pair, including its source page number.

When `strict_type=False`, which is the default, `extract_book_doi_metadata()` can still
accept a DOI if Crossref returns an unknown work type but the page-count
heuristic says the PDF is book-like. If Crossref clearly identifies the work as
journal-like, it is still rejected by the book helper. An unknown type can be
returned for classification, but it never triggers ISBN scanning; ISBN
extraction requires a Crossref-confirmed complete book type.

The general entry point can also infer a coarse work category:

```python
result = extract_doi_metadata("unknown.pdf", article_page_limit=80)

print(result.inferred_kind)           # "journal", "book", or None
print(result.classification_source)   # "page-count", "crossref", or None
print(result.page_count)
```

By default, `extract_doi_metadata()` first makes a simple page-count guess:
PDFs with 80 pages or fewer are treated as journal-like, and longer PDFs are
treated as book-like. If Crossref returns a known work type, the Crossref type
overrides the page-count guess.

### Publisher helpers

```python
from pydfdoi import PUBLISHERS, publisher_for_doi, publisher_for_name

publisher = publisher_for_doi("10.1038/s41586-020-2649-2")
publisher = publisher_for_name("John Wiley & Sons")
```

The publisher table is a curated starter list of common publishers, DOI
prefixes, abbreviations, and aliases. It is intentionally not exhaustive:
DOI prefixes are assigned to registrants and may remain in use after publisher
mergers, platform changes, or imprint transfers.

### Crossref page labels

Use `update_pdf_page_labels_from_crossref()` to extract a DOI, query Crossref,
and update PageLabels for a paginated component-level work.

```python
from pydfdoi import update_pdf_page_labels_from_crossref

plan = update_pdf_page_labels_from_crossref(
    "article.pdf",
    extra_placement="auto",
)
```

For a Crossref page range such as `10-12`, a four-page PDF is labeled as:

```text
cover page, 10, 11, 12
```

The function only writes labels when Crossref `page` is a conventional range
such as `10-12` or `S10-S12` and the record is not a whole-publication
container. Article-number-only records and ambiguous page values return `None`
without changing page labels. If the current PDF page labels already match the
planned labels, the PDF is left untouched. The former
`align_journal_article_page_labels()` name remains as a compatibility alias.

Because Crossref usually does not say whether extra PDF pages are at the front
or the back, `extra_placement` controls how extra pages are assigned:

- `auto`: search extracted PDF text for the article page numbers or DOI.
- `front`: extra pages are before the article content.
- `back`: extra pages are after the article content.
- `split`: extra pages are split between front and back.

## Windows Context Menu

The repository includes compatibility scripts for Windows Explorer workflows.

Run PowerShell in the project folder:

```powershell
.\install_context_menu.ps1
```

Run the installer in the normal interactive user session, not as another
administrator account, because the menu is stored under that user's `HKCU`
registry hive.

This adds one `PyDF DOI` PDF right-click submenu with five entries:

- `Update DOI metadata + Crossref page labels`
- `Update DOI metadata + Rename article/book`
- `Update book DOI and ISBN metadata`
- `Copy PDF + set Owner`
- `Copy annotations to another PDF`

EPUB files receive their own `PyDF DOI` submenu with
`Rename article from EPUB metadata`. It only performs local EPUB parsing and
filename renaming; PDF-only metadata and page-label actions are not shown.

The standalone `Update DOI metadata only`, `Rename article/book`, and
`Align page labels` actions are provided by the ZotLink Windows PDF submenu
after installing ZotLink. They are no longer registered by PyDF DOI.

It also installs SendTo shortcuts, which are usually the most reliable route
for processing multiple selected PDFs in Windows Explorer. The current launcher intentionally keeps the console window visible so the Owner input flow remains reliable.

The installer also adds a `PyDF DOI` submenu when you right-click a folder, or
right-click the empty background inside an open folder. Those folder menus
contain the two batch commands `Sort articles by starting page` and
`Rename + sort articles by starting page`. Each command processes the PDF
files directly inside that folder as one batch.

The combined folder command refreshes the folder after citation renaming,
matching the original notebook workflow. A PDF whose citation rename fails is
therefore still included in page-order sorting. Re-running a folder safely
replaces existing `01_`, `02_`, ... prefixes instead of stacking them.

To uninstall:

```powershell
.\install_context_menu.ps1 -Uninstall
```

`pdf_doi_tool.py` is kept as a compatibility wrapper for these scripts and for
older local workflows.

## Development

Project layout:

```text
src/
  pydfdoi/
    __init__.py
    annotations.py
    citation.py
    cli.py
    crossref.py
    doi.py
    epub.py
    metadata.py
    page_labels.py
    pdf.py
    processing.py
    publishers.py
tests/
```

Run tests:

```powershell
C:\Users\yezi_\AppData\Local\Programs\Python\Python314\python.exe -m pytest
```

Build local distributions:

```powershell
C:\Users\yezi_\AppData\Local\Programs\Python\Python314\python.exe -m build
```

Check built distributions before publishing:

```powershell
C:\Users\yezi_\AppData\Local\Programs\Python\Python314\python.exe -m twine check dist/*
```

Publisher-specific observations and heuristic notes live in
[docs/development-notes.md](docs/development-notes.md).

## Release Notes

Current version: `0.1.4`

See [CHANGELOG.md](CHANGELOG.md) for the full version history.

## Publishing

Before publishing a new release:

1. Update `version` in `pyproject.toml`.
2. Update `__version__` in `src/pydfdoi/__init__.py`.
3. Add a new entry to `CHANGELOG.md`.
4. Run `python -m pytest`.
5. Run `python -m build`.
6. Run `python -m twine check dist/*`.
7. Tag the release in Git.
8. Upload to PyPI with `python -m twine upload dist/*`.

For the first PyPI upload, create an account-wide API token on PyPI and run the
local helper:

```powershell
.\scripts\publish_pypi.ps1 -SkipBuild
```

The helper prompts for the token without echoing it, sets Twine credentials only
for that process, uploads the built `0.1.4` distributions, and clears the
temporary environment variables afterward.

## License

`pydfdoi` is released under the MIT License. See [LICENSE](LICENSE).

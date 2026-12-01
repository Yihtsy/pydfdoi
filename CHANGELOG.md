# Changelog

All notable changes to `pydfdoi` are documented in this file.

## [0.1.4] - 2026-12-01

- Added native PDF annotation copying with `extract_pdf_annotation_copy_info()`,
  `update_pdf_annotations()`, and `process_pdf_annotation_copy()`. Corresponding
  pages are validated by page count, CropBox, rotation, and UserUnit before
  highlights, underlines, free-text boxes, notes, drawings, appearance streams,
  and other `/Annots` objects are copied.
- Added CLI mode `annotation-copy`, a PDF right-click action, and a SendTo
  shortcut. The workflow preserves both inputs, writes a separately named PDF,
  and reopens it to verify the final annotation count.
- Documented two primary annotation-migration workflows: moving notes from an
  online-first article to its final published PDF when pagination and layout
  are unchanged, and moving ebook notes from a lower-quality assembled PDF to
  a cleaner replacement edition. The feature is intended for readers who care
  strongly about keeping a polished, consistent PDF library.
- Raised the pikepdf requirement to 10.9 because native annotation copying was
  introduced in that release.

- Added local journal-EPUB metadata extraction through
  `extract_epub_metadata()`. It reads structured authors, the formal
  `datePublished` year, full/main/subtitle forms, journal name, and DOI from
  the EPUB package and XHTML without querying Crossref.
- Added `process_epub_rename()`, CLI mode `epub-rename`, automatic EPUB support
  in the general `rename` mode, and a dedicated Windows EPUB context-menu and
  SendTo action. EPUB filenames follow the existing PDF citation convention.
- Verified the Taylor & Francis parser against 18 user-provided Aphasiology
  EPUB files; their formal issue year is 2026 even where the DOI contains 2025.
- Reduced the Taylor & Francis EPUB fast path to one XHTML member read and a
  targeted structured-tag scan without building a full XML tree; the standard
  XML/container/OPF discovery path is now lazy fallback only.

- Migrated `pdfsignmark_v1.2.py` into a `Copy PDF + set Owner` right-click/SendTo action. It prompts once for Owner, copies selected PDFs to `D:\临时发书`, preserves the source files, and adds `_1`, `_2`, ... for collisions.

- Changed `Rename article/book` to perform filename renaming only. It no longer
  writes DOI, ISBN, title, or viewer metadata; book ISBN handling remains in the
  separate book metadata action.
- Added a dedicated DOI-only CLI/right-click action that updates `/doi`,
  `/doiURL`, `/Title`, first-page opening, and filename display without scanning
  or writing ISBN data. ISBN extraction in normal update and rename workflows
  now runs only after Crossref confirms a complete book type.
- Generalized DOI-driven page-label repair from journal articles to paginated
  Crossref component records, including proceedings articles and book
  chapters, while skipping whole books, complete proceedings, and other
  container-level records. Added public functions
  `update_pdf_page_labels_from_crossref()` and
  `process_crossref_page_labels()`; the journal-named functions remain
  compatibility aliases.
- Added a `page-labels-only` mode and Windows entry that changes only PDF page
  labels, while retaining the existing combined metadata and page-label action.
- Removed issue-level article sorting actions from the single-PDF context menu;
  they remain available for folders and multi-file SendTo workflows under
  clearer "sort articles by starting page" names.
- Replaced generic `skip-*` labels with `cover page` for one article cover page,
  `Frontmatter-*` for multiple front pages, and `Endmatter*` for back pages.
- Added copyright-page extraction for checksum-validated, officially
  hyphenated ISBN-13 values, recorded separately for hardcover, paperback,
  ebook, PDF, and EPUB editions.
- Added `copyright_year` extraction that requires an explicit `©` marker and
  therefore ignores publication-history years.
- Standardized the primary API prefixes: `extract_*` reads metadata and
  `update_*` writes it; the former `capture_*` names remain compatible aliases.
- Extended metadata-only CLI and Windows right-click workflows to record DOI
  and format-specific ISBN fields in PDF metadata. Copyright-year extraction
  remains read-only and is not persisted to PDF metadata.
- Added the old notebook batch page-prefix workflow to `pydfdoi`, including
  CLI modes and Windows right-click/SendTo entries for `page-prefixes` and
  `rename-page-prefixes`.
- Added folder and folder-background right-click entries for the page-prefix
  workflows; passing a folder now processes its top-level PDFs as one batch.
- Matched the original notebook's two-pass folder behavior by refreshing all
  PDFs before page-prefix sorting, including citation-rename failures, and made
  existing numeric prefixes safe to reorder without filename collisions.
- Added printed-page parsing for older JQL, Linguistic Typology, and Cognitive
  Linguistics headers, while limiting fallback matches to the first-page header
  area so references cannot be mistaken for article pagination.
- Fixed DOI extraction for older De Gruyter spacing such as
  `10.1515/LITY .2011.009`, including recovery when a previously truncated DOI
  is already present in PDF metadata.

The project follows semantic versioning before `1.0.0` with the usual
pre-1.0 caveat: public APIs may still change while the package is stabilizing.

## [0.1.2] - 2026-10-01

### Added

- Added Windows context-menu and SendTo entries for journal article page-label
  alignment.
- Added automatic article start-page inference for page-label alignment by
  searching extracted PDF text for Crossref page numbers or DOI text.

### Changed

- Grouped Windows Explorer actions under one `PyDF DOI` PDF right-click submenu.
- Changed the page-label action to also write DOI metadata, DOI URL, title, and
  first-page viewer settings without renaming the file.
- Restricted page-label alignment to Crossref journal-like work types so book
  PDFs are skipped.
- Restricted page-label writing to conventional Crossref page ranges, such as
  `10-12`; article-number and ambiguous page values are now skipped.
- Skipped page-label rewrites when the existing PDF page labels already match
  the planned labels.

## [0.1.1] - 2026-10-01

### Changed

- Renamed the public package, import package, CLI command, and GitHub repository
  target from `pdfdoi` to `pydfdoi` after PyPI rejected `pdfdoi` as too similar
  to an existing project name.
- Kept `pdfdoi` as a compatibility console command.

## [0.1.0] - 2026-10-01

### Added

- Initial package structure using the `src/pydfdoi` layout.
- Command-line entry point: `pydfdoi`.
- DOI extraction from PDF metadata and the first pages of PDF text.
- Command-line DOI scanning defaults to 20 pages to better support ebooks.
- PDF metadata writing for `/doi`, `/doiURL`, `/Title`, viewer title behavior,
  and first-page opening.
- Python 3.14 is the target development and runtime environment.
- `pikepdf` is the primary PDF writing backend for metadata and page-label
  updates, with `pypdf` retained for text extraction and verification.
- `capture_and_write_doi_metadata()` for metadata-only PDF cleanup without
  renaming.
- Crossref lookup support for DOI metadata.
- Citation-based PDF renaming with filenames such as
  `Author et al. Year Title.pdf`.
- Journal article PDF page-label alignment from Crossref page metadata.
- Journal/book/general DOI metadata capture functions:
  `capture_journal_doi()`, `capture_book_doi()`, and `capture_doi_metadata()`.
- Curated publisher helper table with common DOI prefixes, abbreviations, and
  aliases.
- John Benjamins DOI prefix support.
- Windows context-menu and SendTo helper scripts.
- Test suite covering DOI normalization, citation filenames, publisher helpers,
  DOI metadata capture, and PDF metadata writing.

### Notes

- Author: Yihtsy <yihtsy@outlook.com>
- This is the first public-ready development release.

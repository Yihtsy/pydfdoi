# Changelog

All notable changes to `pydfdoi` are documented in this file.

The project follows semantic versioning before `1.0.0` with the usual
pre-1.0 caveat: public APIs may still change while the package is stabilizing.

## [0.1.2] - 2026-10-01

### Added

- Added Windows context-menu and SendTo entries for journal article page-label
  alignment.

### Changed

- Grouped Windows Explorer actions under one `PyDF DOI` PDF right-click submenu.
- Restricted page-label alignment to Crossref journal-like work types so book
  PDFs are skipped.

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

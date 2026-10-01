# Changelog

All notable changes to `pdfdoi` are documented in this file.

The project follows semantic versioning before `1.0.0` with the usual
pre-1.0 caveat: public APIs may still change while the package is stabilizing.

## [0.1.0] - 2026-10-01

### Added

- Initial package structure using the `src/pdfdoi` layout.
- Command-line entry point: `pdfdoi`.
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

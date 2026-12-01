# Development Notes

This file records observed publisher/platform behavior and practical heuristics
that help guide `pydfdoi` development. These notes are not formal standards; they
are field notes used to decide what the package should try next when DOI
metadata is missing, oddly formatted, or publisher-specific.

## Ebook DOI Discovery

### Taylor & Francis journal EPUB

- User-provided sample set inspected on 2026-10-16: 18 Aphasiology EPUB files.
- `EPUB/package.opf` consistently contains the complete title, one
  `dc:creator` per author, and the DOI in `dc:identifier`, but no publication
  year. `dcterms:modified` is the EPUB generation time and must not be used as
  the article publication year.
- `EPUB/xhtml/index.xhtml` contains structured ScholarlyArticle fields:
  `datePublished`, author `givenName` and `familyName`, the full `h1` title,
  journal name, and DOI link.
- Several sample DOI strings contain `2025`, while the issue citation and
  `datePublished` identify the formal publication year as 2026. Therefore the
  DOI year is not a valid publication-year fallback.
- A colon in the title is retained in the extracted full title and also split
  into `main_title` and `subtitle` fields. Windows filename sanitization uses
  the same shared citation formatter as PDF renaming.

### John Benjamins

- Publisher prefix currently tracked: `10.1075`.
- Useful abbreviation in this package: `John Benjamins`.
- Observed behavior: John Benjamins books from around 2015 onward may include a
  book DOI on the copyright page.
- Practical implication: ebook DOI detection should scan beyond the first few
  pages. The command-line default is currently 20 pages so a DOI on page 5 is
  included.
- Text extraction note: PDFs may extract the label as `DOI 10.1075/...` or with
  spacing around punctuation, such as `10 . 1075 / ...`. DOI detection should
  tolerate this simple spacing noise.
- Older De Gruyter journal PDFs may split a suffix after an otherwise valid DOI,
  for example `10.1515/LITY .2011.009`. Punctuation compaction must happen
  before accepting a shorter partial DOI, and a complete text DOI should replace
  a matching truncated DOI already stored in PDF metadata.

## Heuristic Notes

- Books often put DOI metadata on title, copyright, series, or front-matter
  pages rather than on page 1.
- Journal articles usually expose DOI information within the first few pages,
  but publisher splash pages or downloaded cover pages can still shift the DOI
  away from page 1.
- Crossref `type` is useful when present, but book-like material can have
  unexpected work types. Page-count and publisher hints are kept as fallback
  signals rather than hard truth.

## Observed Publisher Names

These publisher strings have been observed in real metadata and are kept as
separate publisher entries rather than being folded into an existing local
abbreviation:

- `Lexington Books/Fortress Academic`
- `Rowman & Littlefield Publishers, Incorporated`

## Observed PDF Metadata Fields

These are field observations from real PDFs. They are useful for publisher
inference, but should be treated as hints rather than authoritative metadata:
PDF producers, ebook vendors, and publisher platforms may write inconsistent
values.

### `EBX_PUBLISHER`

- Observed values:
  - `Cambridge University Press`
  - `CSLI`
  - `Cengage Learning - M.U.A`
  - `SAGE Publications`
  - `University of Michigan Press`
  - `Wiley`
- Practical implication: when DOI text extraction is weak or Crossref lookup has
  not yet succeeded, `EBX_PUBLISHER` can be used as a publisher hint. It should
  map through the same alias table as Crossref publisher names, for example
  `Cambridge University Press` -> `CUP`, `CSLI` -> `CSLI`,
  `SAGE Publications` -> `SAGE`, `University of Michigan Press` -> `UMP`, and
  `Wiley` -> `Wiley`. `Cengage Learning - M.U.A` is currently kept as its own
  observed publisher value until a clearer local abbreviation is needed.
- Implementation note: do not overwrite existing DOI metadata based only on
  this field. Use it to choose scanning heuristics, rename year rules, or
  publisher-specific extraction fallbacks.

## Page-Label Alignment Field Notes

These notes describe publisher or database pages that may appear before or
after the article body. They are intended to support conservative page-label
alignment. If a rule is uncertain, prefer skipping page-label rewriting over
rewriting a PDF incorrectly.

### Taylor & Francis / tandfonline

- Terminology: call the platform-generated citation/download page an
  **article cover page** in UI and documentation, and assign the PDF Page Label
  `cover page`. This distinguishes it from the article's own title/first content
  page and from an issue-level front cover. EBSCO's official content-delivery
  guidance likewise recommends `Cover` (or similar) as the page label for a
  cover page.
- References:
  - Taylor & Francis example PDF:
    https://www.tandfonline.com/doi/pdf/10.1080/13501763.2023.2294143
  - EBSCO Journal Content Delivery Guidelines:
    https://about.ebsco.com/sites/default/files/acquiadam-assets/Journal_Content_Delivery_Guidelines.pdf

- User-provided examples inspected on 2026-10-01:
  - Aphasiology 40(8), Che & Huang 2026, DOI `10.1080/02687038.2025.2510323`.
  - Aphasiology 40(8), Yih et al. 2026, DOI `10.1080/02687038.2025.2511217`.
- Observed behavior: downloaded Taylor & Francis PDFs can include an extra
  citation/download cover page before the article body. In the inspected files,
  PDF page 1 is the cover page and PDF page 2 is the article's first content
  page.
- Strong cover-page text signals:
  - Journal title near the top, followed by ISSN print/online information.
  - `Journal homepage: www.tandfonline.com/journals/...`.
  - `To cite this article:`.
  - `To link to this article: https://doi.org/...`.
  - `Published online:`.
  - `Submit your article to this journal`.
  - `Article views:`.
  - `View related articles`.
  - `View Crossmark data`.
  - `Full Terms & Conditions of access and use can be found at`.
- Article-body first-page signals:
  - Article title and author list are repeated without the `To cite this
    article` boilerplate.
  - Affiliation lines appear.
  - `ABSTRACT` appears early on the page.
- Practical implication: when Crossref has a conventional page range and the
  first PDF page matches the Taylor & Francis cover-page signals, treat the
  first PDF page as a front extra page. The article page labels should start on
  PDF page 2.
- Confidence rule: this should be a high-confidence rule only when several of
  the cover-page signals co-occur. A single `tandfonline.com` or DOI URL alone
  is not enough, because those can also appear on article body pages.

### EBSCO

- User observation: EBSCO database PDFs may include an extra page at the end.
- Status: pending concrete PDF examples.
- Practical implication for future development: look for terminal database
  boilerplate before assigning all extra pages to the front. Until examples are
  inspected, do not hard-code an EBSCO back-page rule.

### Project MUSE

- User observation: Project MUSE PDFs may include an extra page at the front.
- Status: pending concrete PDF examples.
- Practical implication for future development: look for Project MUSE-specific
  first-page boilerplate before assigning a front extra page. Until examples
  are inspected, do not hard-code a Project MUSE front-page rule.

## Maintenance Checklist

When a publisher-specific DOI failure is found:

1. Record the publisher, DOI prefix, approximate publication years, and where
   the DOI appears in this file.
2. Add or update the publisher entry in `src/pydfdoi/publishers.py`.
3. Add a focused test if the failure involves parsing, normalization, or a known
   prefix.
4. Prefer broad, explainable heuristics over a one-off special case.

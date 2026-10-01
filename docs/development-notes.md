# Development Notes

This file records observed publisher/platform behavior and practical heuristics
that help guide `pydfdoi` development. These notes are not formal standards; they
are field notes used to decide what the package should try next when DOI
metadata is missing, oddly formatted, or publisher-specific.

## Ebook DOI Discovery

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

## Heuristic Notes

- Books often put DOI metadata on title, copyright, series, or front-matter
  pages rather than on page 1.
- Journal articles usually expose DOI information within the first few pages,
  but publisher splash pages or downloaded cover pages can still shift the DOI
  away from page 1.
- Crossref `type` is useful when present, but book-like material can have
  unexpected work types. Page-count and publisher hints are kept as fallback
  signals rather than hard truth.

## Maintenance Checklist

When a publisher-specific DOI failure is found:

1. Record the publisher, DOI prefix, approximate publication years, and where
   the DOI appears in this file.
2. Add or update the publisher entry in `src/pydfdoi/publishers.py`.
3. Add a focused test if the failure involves parsing, normalization, or a known
   prefix.
4. Prefer broad, explainable heuristics over a one-off special case.

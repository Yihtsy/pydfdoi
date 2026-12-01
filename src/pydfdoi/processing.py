"""High-level PDF processing workflow."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from uuid import uuid4

from pypdf import PdfReader

from .annotations import extract_pdf_annotation_copy_info, update_pdf_annotations
from .citation import build_citation_filename, unique_path
from .crossref import fetch_crossref_item, is_whole_book_type
from .page_labels import ExtraPlacement, update_pdf_page_labels_from_crossref
from .page_prefixes import PdfPagePrefixInfo, extract_page_prefix_info
from .pdf import (
    DEFAULT_OWNER_TARGET_DIRECTORY,
    capture_and_write_doi_metadata,
    copy_pdf_with_owner,
    extract_doi,
    update_pdf_metadata,
    write_pdf_metadata,
)


_COPYRIGHT_YEAR_RE = re.compile(
    r"©\s*(?:copyright(?:ed)?(?:\s+in)?\s*)?(?P<year>(?:18|19|20|21)\d{2})",
    re.IGNORECASE,
)


def _extract_book_copyright_year(path: Path, *, max_pages: int) -> int | None:
    """Read the first explicit © year from a book's front matter."""
    try:
        reader = PdfReader(str(path))
    except Exception:
        return None

    for index in range(min(len(reader.pages), max_pages)):
        try:
            text = reader.pages[index].extract_text() or ""
        except Exception:
            continue
        match = _COPYRIGHT_YEAR_RE.search(text)
        if match:
            return int(match.group("year"))
    return None

@dataclass
class PdfResult:
    path: Path
    ok: bool
    doi: str | None = None
    renamed_to: Path | None = None
    error: str | None = None
    isbn_hardcover: str | None = None
    isbn_paperback: str | None = None
    isbn_ebook: str | None = None
    isbn_pdf: str | None = None
    isbn_epub: str | None = None
    copyright_year: int | None = None
    page_raw: str | None = None
    article_num: int | None = None
    output_path: Path | None = None
    annotations_copied: int | None = None


def process_pdf_owner_copy(
    path: Path | str,
    owner_name: str,
    *,
    target_directory: Path | str = DEFAULT_OWNER_TARGET_DIRECTORY,
    dry_run: bool = False,
) -> PdfResult:
    """Copy one PDF to the target directory and set Owner on the copy."""
    source = Path(path)
    try:
        source = source.resolve()
        target = copy_pdf_with_owner(
            source,
            target_directory=target_directory,
            owner_name=owner_name,
            dry_run=dry_run,
        )
        print(f"[Owner] {source.name} -> {target}")
        return PdfResult(path=source, ok=True, renamed_to=target)
    except Exception as exc:
        return PdfResult(path=source, ok=False, error=str(exc))


def process_pdf_annotation_copy(
    source_pdf: Path | str,
    target_pdf: Path | str,
    *,
    output_path: Path | str | None = None,
    dry_run: bool = False,
) -> PdfResult:
    """Copy all native annotations from a source PDF to matching target pages."""
    source = Path(source_pdf)
    try:
        source = source.resolve()
        target = Path(target_pdf).resolve()
        if output_path is None:
            desired_output = target.with_name(f"{target.stem} - annotations{target.suffix}")
            output = unique_path(desired_output)
        else:
            output = Path(output_path).resolve()

        if dry_run:
            info = extract_pdf_annotation_copy_info(source, target)
            annotations_copied = info.source_annotation_count
        else:
            report = update_pdf_annotations(source, target, output)
            annotations_copied = report.annotations_copied

        print(
            f"[Annotations] {annotations_copied} copied from {source.name} "
            f"to {output.name}"
        )
        return PdfResult(
            path=source,
            ok=True,
            output_path=output,
            annotations_copied=annotations_copied,
        )
    except Exception as exc:
        return PdfResult(path=source, ok=False, error=str(exc))

def rename_by_citation(
    path: Path | str,
    doi: str | None = None,
    *,
    publisher: str | None = None,
    document_type: str = "journal_article",
    max_pages: int = 20,
    dry_run: bool = False,
) -> Path:
    path = Path(path)
    if path.suffix.lower() != ".pdf":
        raise RuntimeError("Not a PDF file")
    if not path.exists():
        raise RuntimeError("File does not exist")

    if not doi:
        print("Extracting DOI from PDF...")
        doi = extract_doi(path, max_pages=max_pages)
    if not doi:
        raise RuntimeError("Failed to extract DOI")

    print("Fetching metadata via DOI...")
    item = fetch_crossref_item(doi)
    if not item:
        raise RuntimeError(f"Crossref has no record for DOI {doi}")

    copyright_year = None
    if is_whole_book_type(item.get("type")):
        try:
            copyright_year = _extract_book_copyright_year(path, max_pages=max_pages)
        except Exception:
            # A book without extractable front matter still uses Crossref year.
            copyright_year = None

    filename = build_citation_filename(
        item,
        doi=doi,
        publisher=publisher,
        document_type=document_type,
        year_override=copyright_year,
        extension=path.suffix,
        parent=path.parent,
    )
    target = path.with_name(filename)
    if target.exists() and target != path:
        target = unique_path(target)
        print(f"[Renamed] target existed; using available name {target.name}")
    if target != path and not dry_run:
        path.rename(target)
    return target


def process_pdf_doi_metadata_only(path: Path | str, *, max_pages: int = 3, dry_run: bool = False) -> PdfResult:
    """Write DOI-only metadata and viewer settings without scanning ISBN pages."""
    path = Path(path)
    try:
        path = path.resolve()
        if path.suffix.lower() != ".pdf":
            return PdfResult(path=path, ok=False, error="Not a PDF file")
        if not path.exists():
            return PdfResult(path=path, ok=False, error="File does not exist")

        doi = capture_and_write_doi_metadata(path, max_pages=max_pages, dry_run=dry_run)
        if not doi:
            return PdfResult(path=path, ok=False, error="DOI not found")
        print(f"[DOI metadata] {path.name}: DOI, DOI URL, title, and viewer settings updated")
        return PdfResult(path=path, ok=True, doi=doi)
    except Exception as exc:
        return PdfResult(path=path, ok=False, error=str(exc))


def process_pdf_doi_metadata_and_rename(
    path: Path | str,
    *,
    max_pages: int = 3,
    dry_run: bool = False,
    publisher: str | None = None,
    document_type: str = "journal_article",
) -> PdfResult:
    """Write DOI metadata first, then rename using the same DOI and Crossref record."""
    path = Path(path)
    try:
        path = path.resolve()
        if path.suffix.lower() != ".pdf":
            return PdfResult(path=path, ok=False, error="Not a PDF file")
        if not path.exists():
            return PdfResult(path=path, ok=False, error="File does not exist")

        doi = capture_and_write_doi_metadata(path, max_pages=max_pages, dry_run=dry_run)
        if not doi:
            return PdfResult(path=path, ok=False, error="DOI not found; rename skipped")

        renamed_to = rename_by_citation(
            path,
            doi=doi,
            publisher=publisher,
            document_type=document_type,
            max_pages=max_pages,
            dry_run=dry_run,
        )
        print(f"[DOI metadata + rename] {path.name} -> {renamed_to.name}")
        return PdfResult(path=path, ok=True, doi=doi, renamed_to=renamed_to)
    except Exception as exc:
        return PdfResult(path=path, ok=False, error=str(exc))

def process_pdf_metadata_only(path: Path | str, *, max_pages: int = 3, dry_run: bool = False) -> PdfResult:
    """Write DOI and Crossref-gated whole-book ISBN metadata."""
    path = Path(path)
    try:
        path = path.resolve()
        if path.suffix.lower() != ".pdf":
            return PdfResult(path=path, ok=False, error="Not a PDF file")
        if not path.exists():
            return PdfResult(path=path, ok=False, error="File does not exist")

        extracted = update_pdf_metadata(path, max_pages=max_pages, dry_run=dry_run)
        if not extracted.doi:
            return PdfResult(path=path, ok=False, error="DOI not found; ISBN scan skipped")
        fields = [name for name, value in (
            ("DOI", extracted.doi),
            ("hardcover ISBN", extracted.isbn_hardcover),
            ("paperback ISBN", extracted.isbn_paperback),
            ("ebook ISBN", extracted.isbn_ebook),
            ("PDF ISBN", extracted.isbn_pdf),
            ("EPUB ISBN", extracted.isbn_epub),
        ) if value]
        print(f"[Metadata] {path.name}: {', '.join(fields)} updated")
        return PdfResult(
            path=path,
            ok=True,
            doi=extracted.doi,
            isbn_hardcover=extracted.isbn_hardcover,
            isbn_paperback=extracted.isbn_paperback,
            isbn_ebook=extracted.isbn_ebook,
            isbn_pdf=extracted.isbn_pdf,
            isbn_epub=extracted.isbn_epub,
            copyright_year=extracted.copyright_year,
        )
    except Exception as exc:
        return PdfResult(path=path, ok=False, error=str(exc))


def process_crossref_page_labels(
    path: Path | str,
    *,
    max_pages: int = 3,
    extra_placement: ExtraPlacement = "auto",
    skipped_label_prefix: str | None = None,
    update_metadata: bool = True,
    dry_run: bool = False,
) -> PdfResult:
    """Apply Crossref page labels, optionally updating PDF metadata first."""
    path = Path(path)
    try:
        path = path.resolve()
        if path.suffix.lower() != ".pdf":
            return PdfResult(path=path, ok=False, error="Not a PDF file")
        if not path.exists():
            return PdfResult(path=path, ok=False, error="File does not exist")

        if update_metadata:
            doi = capture_and_write_doi_metadata(path, max_pages=max_pages, dry_run=dry_run)
            print(f"[Metadata] {path.name}: DOI fields and first-page view updated")
        else:
            doi = extract_doi(path, max_pages=max_pages)
            print(f"[Page labels] {path.name}: DOI extracted without changing metadata")
        if not doi:
            return PdfResult(path=path, ok=False, error="DOI not found")

        plan = update_pdf_page_labels_from_crossref(
            path,
            doi=doi,
            max_pages=max_pages,
            extra_placement=extra_placement,
            skipped_label_prefix=skipped_label_prefix,
            dry_run=dry_run,
        )
        if not plan:
            print(
                f"[Page labels skipped] {path.name}: Crossref record is a whole-publication "
                "container or has no conventional page range"
            )
            return PdfResult(path=path, ok=True, doi=doi)

        labels = PdfReader(str(path)).page_labels
        preview = ", ".join(labels[: min(len(labels), 8)])
        action = "already aligned" if plan.already_aligned else "updated"
        print(
            f"[Page labels {action}] {path.name}: paginated work starts at PDF page {plan.article_start_index + 1}, "
            f"front extras: {plan.front_extra_pages}, back extras: {plan.back_extra_pages}"
        )
        print(f"[Page labels verify] {path.name}: {preview}")
        return PdfResult(path=path, ok=True, doi=doi)
    except Exception as exc:
        return PdfResult(path=path, ok=False, error=str(exc))


def process_journal_page_labels(
    path: Path | str,
    *,
    max_pages: int = 3,
    extra_placement: ExtraPlacement = "auto",
    skipped_label_prefix: str | None = None,
    update_metadata: bool = True,
    dry_run: bool = False,
) -> PdfResult:
    """Compatibility alias for :func:`process_crossref_page_labels`."""
    return process_crossref_page_labels(
        path,
        max_pages=max_pages,
        extra_placement=extra_placement,
        skipped_label_prefix=skipped_label_prefix,
        update_metadata=update_metadata,
        dry_run=dry_run,
    )


def process_page_prefixes(
    pdf_paths: list[Path | str],
    *,
    max_pages: int = 20,
    page_number: int | None = None,
    forced_year: int | None = None,
    dry_run: bool = False,
) -> list[PdfResult]:
    """Sort PDFs by article page number and add 01_, 02_, ... prefixes."""
    paths = [Path(path) for path in pdf_paths]
    print(f"Processing {len(paths)} files...")
    print("-" * 60)

    results: list[PdfResult] = []
    file_info_list: list[PdfPagePrefixInfo] = []
    for index, raw_path in enumerate(paths, 1):
        path = raw_path.resolve()
        print(f"\n[{index}/{len(paths)}] Analyzing: {path.name}")
        if path.suffix.lower() != ".pdf":
            print("   Skipped: not a PDF file")
            results.append(PdfResult(path=path, ok=False, error="Not a PDF file"))
            continue
        if not path.exists():
            print("   Skipped: file does not exist")
            results.append(PdfResult(path=path, ok=False, error="File does not exist"))
            continue

        try:
            info = extract_page_prefix_info(
                path,
                max_pages=max_pages,
                page_number=page_number,
                forced_year=forced_year,
            )
        except Exception as exc:
            print(f"   Skipped: metadata lookup failed - {exc}")
            results.append(PdfResult(path=path, ok=False, error=str(exc)))
            continue
        if not info:
            results.append(PdfResult(path=path, ok=False, error="DOI or page metadata not found"))
            continue

        file_info_list.append(info)
        print(f"   Author: {info.author}")
        print(f"   Year: {info.year}")
        print(f"   Page: {info.page_raw} (sort key: {info.article_num})")

    if not file_info_list:
        print("\nNo valid files to process.")
        return results

    file_info_list.sort(key=lambda info: info.article_num)

    print("\n" + "=" * 60)
    print(f"Sorted {len(file_info_list)} files by page number:")
    for index, info in enumerate(file_info_list, 1):
        print(f"  {index:02d}. Page {info.article_num} (raw: {info.page_raw}): {info.original_path.name}")

    print("\n" + "=" * 60)
    print("Adding sequential prefix to filenames...")

    rename_plans: list[tuple[PdfPagePrefixInfo, Path, Path]] = []
    source_paths = {info.original_path.resolve() for info in file_info_list}
    desired_paths: set[Path] = set()
    for index, info in enumerate(file_info_list, 1):
        original_path = info.original_path
        base_name = original_path.name
        if len(base_name) >= 4 and base_name[:2].isdigit() and base_name[2] == "_":
            base_name = base_name[3:]
        new_path = original_path.with_name(f"{index:02d}_{base_name}")
        resolved_target = new_path.resolve()
        if resolved_target in desired_paths:
            error = f"Duplicate target filename: {new_path.name}"
            print(f"Failed: {error}")
            results.append(PdfResult(path=original_path, ok=False, doi=info.doi, error=error))
            continue
        if new_path.exists() and resolved_target not in source_paths:
            error = f"Target file already exists: {new_path.name}"
            print(f"Failed: {error}")
            results.append(PdfResult(path=original_path, ok=False, doi=info.doi, error=error))
            continue
        desired_paths.add(resolved_target)
        rename_plans.append((info, original_path, new_path))

    staged: list[tuple[PdfPagePrefixInfo, Path, Path, Path]] = []
    try:
        if not dry_run:
            batch_id = uuid4().hex
            for stage_index, (info, original_path, new_path) in enumerate(rename_plans, 1):
                if original_path == new_path:
                    continue
                temp_path = original_path.with_name(f".pydfdoi-prefix-{batch_id}-{stage_index}.tmp")
                original_path.rename(temp_path)
                staged.append((info, original_path, temp_path, new_path))
            for _, _, temp_path, new_path in staged:
                temp_path.rename(new_path)
    except Exception as exc:
        for _, original_path, temp_path, new_path in reversed(staged):
            current_path = new_path if new_path.exists() else temp_path
            if current_path.exists() and not original_path.exists():
                current_path.rename(original_path)
        error = str(exc)
        print(f"Failed: batch prefix rename rolled back - {error}")
        results.extend(PdfResult(path=info.original_path, ok=False, doi=info.doi, error=error) for info in file_info_list)
        return results

    for info, original_path, new_path in rename_plans:
        if original_path == new_path:
            print(f"Skip: {original_path.name} already has the correct prefix")
        else:
            print(f"{original_path.name} -> {new_path.name}")
        results.append(
            PdfResult(
                path=original_path,
                ok=True,
                doi=info.doi,
                renamed_to=new_path,
                page_raw=info.page_raw,
                article_num=info.article_num,
            )
        )

    success_count = sum(1 for result in results if result.ok)
    fail_count = len(results) - success_count
    print("\n" + "=" * 60)
    print(f"Done! Success: {success_count}, Failed: {fail_count}")
    return results


def batch_rename_by_page(
    pdf_paths: list[Path | str],
    *,
    page_number: int | None = None,
    publisher: str | None = None,
    document_type: str = "journal_article",
    forced_year: int | None = None,
    max_pages: int = 20,
    dry_run: bool = False,
) -> bool:
    """Compatibility wrapper for the original handytool batch page-prefix helper."""
    del publisher, document_type
    results = process_page_prefixes(
        pdf_paths,
        max_pages=max_pages,
        page_number=page_number,
        forced_year=forced_year,
        dry_run=dry_run,
    )
    return any(result.ok for result in results)


def process_pdf(
    path: Path | str,
    *,
    rename: bool,
    max_pages: int,
    dry_run: bool,
    publisher: str | None = None,
    document_type: str = "journal_article",
) -> PdfResult:
    path = Path(path)
    try:
        path = path.resolve()
        if path.suffix.lower() != ".pdf":
            return PdfResult(path=path, ok=False, error="Not a PDF file")
        if not path.exists():
            return PdfResult(path=path, ok=False, error="File does not exist")

        doi = extract_doi(path, max_pages=max_pages)
        if not doi:
            return PdfResult(path=path, ok=False, error="DOI not found")

        print(f"[DOI] {path.name}: {doi}")

        renamed_to = None
        if rename:
            renamed_to = rename_by_citation(
                path,
                doi,
                publisher=publisher,
                document_type=document_type,
                max_pages=max_pages,
                dry_run=dry_run,
            )
            if renamed_to != path:
                print(f"[Renamed] {path.name} -> {renamed_to.name}")
            else:
                print(f"[Skipped] {path.name}: name already matches")
        else:
            write_pdf_metadata(path, doi, title_from_filename=True, dry_run=dry_run)
            print(f"[Metadata] {path.name}: /doi and /doiURL updated")

        return PdfResult(path=path, ok=True, doi=doi, renamed_to=renamed_to)
    except Exception as exc:
        return PdfResult(path=path, ok=False, error=str(exc))

"""Command-line interface for pydfdoi."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Iterable

from .epub import process_epub_rename
from .pdf import DEFAULT_OWNER_TARGET_DIRECTORY, prompt_owner_name
from .processing import (
    process_crossref_page_labels,
    process_page_prefixes,
    process_pdf,
    process_pdf_annotation_copy,
    process_pdf_doi_metadata_and_rename,
    process_pdf_doi_metadata_only,
    process_pdf_metadata_only,
    process_pdf_owner_copy,
)


def choose_files_with_dialog() -> list[str]:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    files = filedialog.askopenfilenames(
        title="Select PDF or EPUB files",
        filetypes=[("Supported files", "*.pdf *.epub"), ("PDF files", "*.pdf"), ("EPUB files", "*.epub"), ("All files", "*.*")],
    )
    root.destroy()
    return list(files)


def choose_pdf_with_dialog(title: str) -> str | None:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        selected = filedialog.askopenfilename(
            title=title,
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
        )
    finally:
        root.destroy()
    return selected or None


def flatten_files(values: Iterable[str]) -> list[Path]:
    paths: list[Path] = []
    for value in values:
        for piece in str(value).splitlines():
            piece = piece.strip().strip('"')
            if piece:
                paths.append(Path(piece))
    return paths


def expand_pdf_directories(paths: Iterable[Path]) -> list[Path]:
    """Expand directories to the PDF files directly inside them."""
    expanded: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        candidates = (
            sorted(
                (child for child in path.iterdir() if child.is_file() and child.suffix.lower() == ".pdf"),
                key=lambda child: child.name.casefold(),
            )
            if path.is_dir()
            else [path]
        )
        for candidate in candidates:
            resolved = candidate.resolve()
            if resolved not in seen:
                seen.add(resolved)
                expanded.append(candidate)
    return expanded


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PDF/EPUB metadata and citation rename tool")
    parser.add_argument("files", nargs="*", help="PDF or EPUB files to process")
    parser.add_argument(
        "--mode",
        choices=(
            "rename",
            "epub-rename",
            "annotation-copy",
            "owner-copy",
            "doi-metadata-and-rename",
            "doi-metadata-only",
            "book-metadata",
            "metadata-only",
            "page-labels",
            "page-labels-only",
            "page-prefixes",
            "rename-page-prefixes",
        ),
        default="rename",
    )
    parser.add_argument("--max-pages", type=int, default=20, help="pages to scan for DOI")
    parser.add_argument("--publisher", help="publisher hint for citation renaming, such as JB, CUP, OUP, dG, or Springer")
    parser.add_argument("--document-type", choices=("journal_article", "book"), default="journal_article")
    parser.add_argument("--extra-placement", choices=("auto", "front", "back", "split"), default="auto")
    parser.add_argument(
        "--skipped-label-prefix",
        help="legacy/custom prefix for all non-article pages; defaults to semantic labels",
    )
    parser.add_argument("--page-number", type=int, help="PDF page index to scan for printed page range; use -1 for last page")
    parser.add_argument("--forced-year", type=int, help="override Crossref year while collecting page-prefix metadata")
    parser.add_argument("--dry-run", action="store_true", help="show actions without writing files")
    parser.add_argument(
        "--target-directory",
        type=Path,
        default=DEFAULT_OWNER_TARGET_DIRECTORY,
        help="target directory for owner-copy mode",
    )
    parser.add_argument("--owner-name", help="Owner value supplied by a GUI launcher")
    parser.add_argument("--target-pdf", type=Path, help="target PDF for annotation-copy mode")
    parser.add_argument("--output-pdf", type=Path, help="output PDF for annotation-copy mode")
    parser.add_argument("--json", action="store_true", help="print machine-readable results")
    return parser.parse_args(argv)


def _result_as_dict(result) -> dict:
    renamed_to = getattr(result, "renamed_to", None)
    output_path = getattr(result, "output_path", None)
    return {
        "path": str(result.path),
        "ok": result.ok,
        "doi": getattr(result, "doi", None),
        "isbn_hardcover": getattr(result, "isbn_hardcover", None),
        "isbn_paperback": getattr(result, "isbn_paperback", None),
        "isbn_ebook": getattr(result, "isbn_ebook", None),
        "isbn_pdf": getattr(result, "isbn_pdf", None),
        "isbn_epub": getattr(result, "isbn_epub", None),
        "copyright_year": getattr(result, "copyright_year", None),
        "page_raw": getattr(result, "page_raw", None),
        "article_num": getattr(result, "article_num", None),
        "renamed_to": str(renamed_to) if renamed_to else None,
        "output_path": str(output_path) if output_path else None,
        "annotations_copied": getattr(result, "annotations_copied", None),
        "error": result.error,
    }


def _finish_results(results: list, *, json_output: bool) -> int:
    if json_output:
        print(json.dumps([_result_as_dict(result) for result in results], ensure_ascii=False, indent=2))
    else:
        ok_count = sum(1 for result in results if result.ok)
        fail_count = len(results) - ok_count
        for result in results:
            if not result.ok:
                print(f"[Failed] {result.path.name}: {result.error}")
        print(f"Done. Success: {ok_count}, failed: {fail_count}")

    if len(results) == 1:
        time.sleep(0.2)
    return 0 if all(result.ok for result in results) else 2


def _run_annotation_copy(args: argparse.Namespace, provided_paths: list[Path]) -> int:
    if len(provided_paths) > 2:
        print("Annotation copy accepts one source PDF and one target PDF.")
        return 1
    if args.target_pdf is not None and len(provided_paths) > 1:
        print("Pass the target either as the second file or with --target-pdf, not both.")
        return 1

    source = provided_paths[0] if provided_paths else None
    if source is None:
        selected_source = choose_pdf_with_dialog("Select the PDF containing annotations")
        source = Path(selected_source) if selected_source else None
    if source is None:
        print("No source PDF was selected.")
        return 1

    target = args.target_pdf or (provided_paths[1] if len(provided_paths) == 2 else None)
    if target is None:
        selected_target = choose_pdf_with_dialog("Select the PDF that should receive annotations")
        target = Path(selected_target) if selected_target else None
    if target is None:
        print("No target PDF was selected.")
        return 1

    result = process_pdf_annotation_copy(
        source,
        target,
        output_path=args.output_pdf,
        dry_run=args.dry_run,
    )
    return _finish_results([result], json_output=args.json)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(list(sys.argv[1:] if argv is None else argv))
    provided_paths = flatten_files(args.files)
    if args.mode == "annotation-copy":
        return _run_annotation_copy(args, provided_paths)

    selected_paths = provided_paths or flatten_files(choose_files_with_dialog())
    folder_inputs = [path for path in selected_paths if path.is_dir()]
    files = selected_paths
    if args.mode in {"page-prefixes", "rename-page-prefixes"}:
        files = expand_pdf_directories(files)
    if not files:
        print("No supported files were found or selected.")
        return 1

    if args.mode == "epub-rename":
        results = [process_epub_rename(path, dry_run=args.dry_run) for path in files]
    elif args.mode == "owner-copy":
        owner_name = args.owner_name if args.owner_name is not None else prompt_owner_name()
        if not owner_name:
            print("Owner input cancelled; no files were copied.")
            return 0
        results = [
            process_pdf_owner_copy(
                path,
                owner_name,
                target_directory=args.target_directory,
                dry_run=args.dry_run,
            )
            for path in files
        ]
    elif args.mode == "doi-metadata-and-rename":
        results = [
            process_pdf_doi_metadata_and_rename(
                path,
                max_pages=args.max_pages,
                dry_run=args.dry_run,
                publisher=args.publisher,
                document_type=args.document_type,
            )
            for path in files
        ]
    elif args.mode == "doi-metadata-only":
        results = [process_pdf_doi_metadata_only(path, max_pages=args.max_pages, dry_run=args.dry_run) for path in files]
    elif args.mode in {"book-metadata", "metadata-only"}:
        results = [process_pdf_metadata_only(path, max_pages=args.max_pages, dry_run=args.dry_run) for path in files]
    elif args.mode in {"page-labels", "page-labels-only"}:
        results = [
            process_crossref_page_labels(
                path,
                max_pages=args.max_pages,
                extra_placement=args.extra_placement,
                skipped_label_prefix=args.skipped_label_prefix,
                update_metadata=args.mode == "page-labels",
                dry_run=args.dry_run,
            )
            for path in files
        ]
    elif args.mode == "page-prefixes":
        results = process_page_prefixes(
            files,
            max_pages=args.max_pages,
            page_number=args.page_number,
            forced_year=args.forced_year,
            dry_run=args.dry_run,
        )
    elif args.mode == "rename-page-prefixes":
        rename_results = [
            process_pdf(
                path,
                rename=True,
                max_pages=args.max_pages,
                dry_run=args.dry_run,
                publisher=args.publisher,
                document_type=args.document_type,
            )
            for path in files
        ]
        # Match the original notebook: refresh a folder after the citation
        # rename pass so files that could not be renamed still get sorted.
        renamed_files = (
            expand_pdf_directories(folder_inputs)
            if folder_inputs
            else [result.renamed_to or result.path for result in rename_results if result.ok]
        )
        prefix_results = process_page_prefixes(
            renamed_files,
            max_pages=args.max_pages,
            page_number=args.page_number,
            forced_year=args.forced_year,
            dry_run=args.dry_run,
        ) if renamed_files else []
        results = rename_results + prefix_results
    else:
        results = [
            (
                process_epub_rename(path, dry_run=args.dry_run)
                if path.suffix.casefold() == ".epub"
                else process_pdf(
                    path,
                    rename=True,
                    max_pages=args.max_pages,
                    dry_run=args.dry_run,
                    publisher=args.publisher,
                    document_type=args.document_type,
                )
            )
            for path in files
        ]

    return _finish_results(results, json_output=args.json)

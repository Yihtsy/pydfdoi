"""Command-line interface for pydfdoi."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Iterable

from .processing import process_journal_page_labels, process_pdf, process_pdf_metadata_only


def choose_files_with_dialog() -> list[str]:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    files = filedialog.askopenfilenames(
        title="Select PDF files",
        filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
    )
    root.destroy()
    return list(files)


def flatten_files(values: Iterable[str]) -> list[Path]:
    paths: list[Path] = []
    for value in values:
        for piece in str(value).splitlines():
            piece = piece.strip().strip('"')
            if piece:
                paths.append(Path(piece))
    return paths


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PDF DOI metadata and citation rename tool")
    parser.add_argument("files", nargs="*", help="PDF files to process")
    parser.add_argument("--mode", choices=("rename", "metadata-only", "page-labels"), default="rename")
    parser.add_argument("--max-pages", type=int, default=20, help="pages to scan for DOI")
    parser.add_argument("--extra-placement", choices=("front", "back", "split"), default="front")
    parser.add_argument("--skipped-label-prefix", default="skip-")
    parser.add_argument("--dry-run", action="store_true", help="show actions without writing files")
    parser.add_argument("--json", action="store_true", help="print machine-readable results")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(list(sys.argv[1:] if argv is None else argv))
    files = flatten_files(args.files) or flatten_files(choose_files_with_dialog())
    if not files:
        print("No files selected.")
        return 1

    if args.mode == "metadata-only":
        results = [process_pdf_metadata_only(path, max_pages=args.max_pages, dry_run=args.dry_run) for path in files]
    elif args.mode == "page-labels":
        results = [
            process_journal_page_labels(
                path,
                max_pages=args.max_pages,
                extra_placement=args.extra_placement,
                skipped_label_prefix=args.skipped_label_prefix,
                dry_run=args.dry_run,
            )
            for path in files
        ]
    else:
        results = [process_pdf(path, rename=True, max_pages=args.max_pages, dry_run=args.dry_run) for path in files]

    if args.json:
        print(
            json.dumps(
                [
                    {
                        "path": str(result.path),
                        "ok": result.ok,
                        "doi": result.doi,
                        "renamed_to": str(result.renamed_to) if result.renamed_to else None,
                        "error": result.error,
                    }
                    for result in results
                ],
                ensure_ascii=False,
                indent=2,
            )
        )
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

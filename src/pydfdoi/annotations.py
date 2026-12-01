"""Copy native PDF annotations between corresponding pages."""

from __future__ import annotations

from dataclasses import dataclass
from math import isclose
from pathlib import Path

import pikepdf


@dataclass(frozen=True)
class PdfAnnotationCopyInfo:
    """Validated source/target annotation counts before copying."""

    source_path: Path
    target_path: Path
    page_count: int
    source_annotation_count: int
    target_annotation_count: int


@dataclass(frozen=True)
class PdfAnnotationCopyReport:
    """Verified result of copying PDF annotations."""

    source_path: Path
    target_path: Path
    output_path: Path
    page_count: int
    annotations_copied: int
    target_annotations_before: int
    output_annotations_after: int


def _validate_pdf_path(path: Path | str, *, label: str) -> Path:
    resolved = Path(path).resolve()
    if resolved.suffix.casefold() != ".pdf":
        raise RuntimeError(f"{label} is not a PDF file")
    if not resolved.exists():
        raise RuntimeError(f"{label} does not exist")
    return resolved


def _annotation_count(page: pikepdf.Page) -> int:
    annotations = page.obj.get("/Annots")
    return len(annotations) if annotations is not None else 0


def _document_annotation_count(pdf: pikepdf.Pdf) -> int:
    return sum(_annotation_count(page) for page in pdf.pages)


def _page_geometry(page: pikepdf.Page) -> tuple[tuple[float, ...], int, float]:
    cropbox = tuple(float(value) for value in page.cropbox)
    rotation = int(page.obj.get("/Rotate", 0)) % 360
    user_unit = float(page.obj.get("/UserUnit", 1))
    return cropbox, rotation, user_unit


def _same_page_geometry(source_page: pikepdf.Page, target_page: pikepdf.Page) -> bool:
    source_box, source_rotation, source_unit = _page_geometry(source_page)
    target_box, target_rotation, target_unit = _page_geometry(target_page)
    return (
        source_rotation == target_rotation
        and isclose(source_unit, target_unit, abs_tol=1e-6)
        and all(
            isclose(source_value, target_value, abs_tol=0.01)
            for source_value, target_value in zip(source_box, target_box, strict=True)
        )
    )


def _inspect_open_pdfs(
    source: pikepdf.Pdf,
    target: pikepdf.Pdf,
    *,
    source_path: Path,
    target_path: Path,
) -> PdfAnnotationCopyInfo:
    if len(source.pages) != len(target.pages):
        raise RuntimeError(
            f"PDF page counts differ: source has {len(source.pages)}, "
            f"target has {len(target.pages)}"
        )

    for page_number, (source_page, target_page) in enumerate(
        zip(source.pages, target.pages, strict=True),
        start=1,
    ):
        if not _same_page_geometry(source_page, target_page):
            raise RuntimeError(
                f"Page {page_number} geometry differs "
                "(CropBox, rotation, or UserUnit)"
            )

    source_count = _document_annotation_count(source)
    if source_count == 0:
        raise RuntimeError("Source PDF has no annotations")
    return PdfAnnotationCopyInfo(
        source_path=source_path,
        target_path=target_path,
        page_count=len(source.pages),
        source_annotation_count=source_count,
        target_annotation_count=_document_annotation_count(target),
    )


def extract_pdf_annotation_copy_info(
    source_pdf: Path | str,
    target_pdf: Path | str,
) -> PdfAnnotationCopyInfo:
    """Validate corresponding pages and count annotations without writing."""
    source_path = _validate_pdf_path(source_pdf, label="Source PDF")
    target_path = _validate_pdf_path(target_pdf, label="Target PDF")
    if source_path == target_path:
        raise RuntimeError("Source PDF and target PDF must be different files")

    with pikepdf.open(source_path) as source, pikepdf.open(target_path) as target:
        return _inspect_open_pdfs(
            source,
            target,
            source_path=source_path,
            target_path=target_path,
        )


def update_pdf_annotations(
    source_pdf: Path | str,
    target_pdf: Path | str,
    output_pdf: Path | str,
) -> PdfAnnotationCopyReport:
    """Copy native annotations onto matching target pages and verify output."""
    source_path = _validate_pdf_path(source_pdf, label="Source PDF")
    target_path = _validate_pdf_path(target_pdf, label="Target PDF")
    output_path = Path(output_pdf).resolve()
    if output_path.suffix.casefold() != ".pdf":
        raise RuntimeError("Output path is not a PDF file")
    if source_path == target_path:
        raise RuntimeError("Source PDF and target PDF must be different files")
    if output_path in {source_path, target_path}:
        raise RuntimeError("Output PDF must not overwrite the source or target PDF")
    if output_path.exists():
        raise FileExistsError(f"Output PDF already exists: {output_path.name}")
    if not output_path.parent.exists():
        raise RuntimeError("Output directory does not exist")

    with pikepdf.open(source_path) as source, pikepdf.open(target_path) as target:
        info = _inspect_open_pdfs(
            source,
            target,
            source_path=source_path,
            target_path=target_path,
        )
        for source_page, target_page in zip(source.pages, target.pages, strict=True):
            target_page.copy_annotations(source_page)
        target.save(output_path)

    with pikepdf.open(output_path) as output:
        output_count = _document_annotation_count(output)
    expected_count = info.source_annotation_count + info.target_annotation_count
    if output_count != expected_count:
        raise RuntimeError(
            f"Annotation verification failed: expected {expected_count}, found {output_count}"
        )

    return PdfAnnotationCopyReport(
        source_path=source_path,
        target_path=target_path,
        output_path=output_path,
        page_count=info.page_count,
        annotations_copied=info.source_annotation_count,
        target_annotations_before=info.target_annotation_count,
        output_annotations_after=output_count,
    )

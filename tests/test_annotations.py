from pathlib import Path

import pikepdf
import pytest

from pydfdoi.annotations import (
    extract_pdf_annotation_copy_info,
    update_pdf_annotations,
)
from pydfdoi.processing import process_pdf_annotation_copy


def _annotation(pdf, subtype: str, rect, contents: str):
    annotation = pikepdf.Dictionary(
        Type=pikepdf.Name.Annot,
        Subtype=pikepdf.Name(subtype),
        Rect=pikepdf.Array(rect),
        Contents=pikepdf.String(contents),
        C=pikepdf.Array([1, 1, 0]),
    )
    if subtype in {"/Highlight", "/Underline"}:
        x0, y0, x1, y1 = rect
        annotation.QuadPoints = pikepdf.Array([x0, y1, x1, y1, x0, y0, x1, y0])
    if subtype == "/FreeText":
        annotation.DA = pikepdf.String("/Helv 10 Tf 0 g")
    appearance = pdf.make_stream(b"q 1 1 0 rg 0 0 40 12 re f Q")
    appearance.Type = pikepdf.Name.XObject
    appearance.Subtype = pikepdf.Name.Form
    appearance.BBox = pikepdf.Array([0, 0, 40, 12])
    annotation.AP = pikepdf.Dictionary(N=appearance)
    return pdf.make_indirect(annotation)


def _make_pdf(path: Path, *, size=(200, 300), annotations=()):
    pdf = pikepdf.new()
    page = pdf.add_blank_page(page_size=size)
    if annotations:
        page.obj.Annots = pikepdf.Array(
            [_annotation(pdf, subtype, rect, contents) for subtype, rect, contents in annotations]
        )
    pdf.save(path)


def test_extract_annotation_copy_info_validates_and_counts(tmp_path):
    source = tmp_path / "source.pdf"
    target = tmp_path / "target.pdf"
    _make_pdf(
        source,
        annotations=(
            ("/Highlight", (10, 10, 60, 22), "highlight"),
            ("/Underline", (10, 30, 60, 42), "underline"),
        ),
    )
    _make_pdf(target, annotations=(("/FreeText", (70, 70, 130, 100), "existing"),))

    info = extract_pdf_annotation_copy_info(source, target)

    assert info.page_count == 1
    assert info.source_annotation_count == 2
    assert info.target_annotation_count == 1


def test_update_pdf_annotations_preserves_types_contents_and_appearances(tmp_path):
    source = tmp_path / "source.pdf"
    target = tmp_path / "target.pdf"
    output = tmp_path / "output.pdf"
    _make_pdf(
        source,
        annotations=(
            ("/Highlight", (10, 10, 60, 22), "highlight"),
            ("/Underline", (10, 30, 60, 42), "underline"),
            ("/FreeText", (70, 70, 130, 100), "text box"),
        ),
    )
    _make_pdf(target)

    report = update_pdf_annotations(source, target, output)

    assert report.annotations_copied == 3
    assert report.output_annotations_after == 3
    with pikepdf.open(output) as copied:
        annotations = list(copied.pages[0].obj.Annots)
        assert [str(annotation.Subtype) for annotation in annotations] == [
            "/Highlight",
            "/Underline",
            "/FreeText",
        ]
        assert [str(annotation.Contents) for annotation in annotations] == [
            "highlight",
            "underline",
            "text box",
        ]
        assert all("/AP" in annotation and "/N" in annotation.AP for annotation in annotations)


def test_update_pdf_annotations_rejects_mismatched_page_geometry(tmp_path):
    source = tmp_path / "source.pdf"
    target = tmp_path / "target.pdf"
    output = tmp_path / "output.pdf"
    _make_pdf(source, size=(200, 300), annotations=(("/Highlight", (10, 10, 60, 22), "a"),))
    _make_pdf(target, size=(300, 300))

    with pytest.raises(RuntimeError, match="Page 1 geometry differs"):
        update_pdf_annotations(source, target, output)

    assert not output.exists()


def test_update_pdf_annotations_retains_existing_target_annotations(tmp_path):
    source = tmp_path / "source.pdf"
    target = tmp_path / "target.pdf"
    output = tmp_path / "output.pdf"
    _make_pdf(source, annotations=(("/Highlight", (10, 10, 60, 22), "copied"),))
    _make_pdf(target, annotations=(("/FreeText", (70, 70, 130, 100), "existing"),))

    report = update_pdf_annotations(source, target, output)

    assert report.target_annotations_before == 1
    assert report.output_annotations_after == 2
    with pikepdf.open(output) as copied:
        assert [str(annotation.Contents) for annotation in copied.pages[0].obj.Annots] == [
            "existing",
            "copied",
        ]


def test_process_pdf_annotation_copy_uses_safe_default_output(tmp_path):
    source = tmp_path / "source.pdf"
    target = tmp_path / "clean.pdf"
    _make_pdf(source, annotations=(("/Highlight", (10, 10, 60, 22), "a"),))
    _make_pdf(target)

    result = process_pdf_annotation_copy(source, target)

    assert result.ok is True
    assert result.annotations_copied == 1
    assert result.output_path == tmp_path / "clean - annotations.pdf"
    assert result.output_path.exists()
    assert source.exists()
    assert target.exists()


def test_process_pdf_annotation_copy_dry_run_does_not_write(tmp_path):
    source = tmp_path / "source.pdf"
    target = tmp_path / "clean.pdf"
    _make_pdf(source, annotations=(("/Highlight", (10, 10, 60, 22), "a"),))
    _make_pdf(target)

    result = process_pdf_annotation_copy(source, target, dry_run=True)

    assert result.ok is True
    assert result.annotations_copied == 1
    assert not result.output_path.exists()

from pathlib import Path

import pydfdoi.cli as cli
from pydfdoi.cli import expand_pdf_directories
from pydfdoi.epub import EpubResult
from pydfdoi.processing import PdfResult


def test_expand_pdf_directories_collects_top_level_pdfs_only(tmp_path):
    (tmp_path / "B.pdf").write_bytes(b"%PDF-1.4\n")
    (tmp_path / "a.PDF").write_bytes(b"%PDF-1.4\n")
    (tmp_path / "notes.txt").write_text("not a PDF", encoding="utf-8")
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "hidden.pdf").write_bytes(b"%PDF-1.4\n")

    expanded = expand_pdf_directories([tmp_path])

    assert [path.name for path in expanded] == ["a.PDF", "B.pdf"]


def test_expand_pdf_directories_deduplicates_explicit_files(tmp_path):
    article = tmp_path / "article.pdf"
    article.write_bytes(b"%PDF-1.4\n")

    expanded = expand_pdf_directories([tmp_path, Path(article)])

    assert expanded == [article]


def test_combined_folder_mode_refreshes_all_pdfs_before_prefixing(tmp_path, monkeypatch):
    first = tmp_path / "first.pdf"
    second = tmp_path / "second.pdf"
    first.write_bytes(b"%PDF-1.4\n")
    second.write_bytes(b"%PDF-1.4\n")
    prefixed_paths = []

    monkeypatch.setattr(
        cli,
        "process_pdf",
        lambda path, **kwargs: PdfResult(path=Path(path), ok=False, error="rename failed"),
    )

    def fake_prefix(paths, **kwargs):
        prefixed_paths.extend(Path(path) for path in paths)
        return []

    monkeypatch.setattr(cli, "process_page_prefixes", fake_prefix)

    exit_code = cli.main(["--mode", "rename-page-prefixes", str(tmp_path)])

    assert exit_code == 2
    assert prefixed_paths == [first, second]


def test_page_labels_only_routes_without_metadata_update(tmp_path, monkeypatch):
    article = tmp_path / "article.pdf"
    article.write_bytes(b"%PDF-1.4\n")
    calls = []

    def fake_page_labels(path, **kwargs):
        calls.append((Path(path), kwargs))
        return PdfResult(path=Path(path), ok=True)

    monkeypatch.setattr(cli, "process_crossref_page_labels", fake_page_labels)

    exit_code = cli.main(["--mode", "page-labels-only", str(article)])

    assert exit_code == 0
    assert calls[0][0] == article
    assert calls[0][1]["update_metadata"] is False


def test_doi_metadata_only_routes_to_doi_focused_processor(tmp_path, monkeypatch):
    article = tmp_path / "article.pdf"
    article.write_bytes(b"%PDF-1.4\n")
    calls = []

    def fake_doi_metadata(path, **kwargs):
        calls.append((Path(path), kwargs))
        return PdfResult(path=Path(path), ok=True, doi="10.1000/example")

    monkeypatch.setattr(cli, "process_pdf_doi_metadata_only", fake_doi_metadata)

    exit_code = cli.main(["--mode", "doi-metadata-only", "--max-pages", "8", str(article)])

    assert exit_code == 0
    assert calls == [(article, {"max_pages": 8, "dry_run": False})]


def test_epub_rename_mode_routes_to_local_epub_processor(tmp_path, monkeypatch):
    article = tmp_path / "article.epub"
    article.write_bytes(b"not needed by mocked processor")
    calls = []

    def fake_epub_rename(path, **kwargs):
        calls.append((Path(path), kwargs))
        return EpubResult(path=Path(path), ok=True, doi="10.1000/example")

    monkeypatch.setattr(cli, "process_epub_rename", fake_epub_rename)

    exit_code = cli.main(["--mode", "epub-rename", str(article)])

    assert exit_code == 0
    assert calls == [(article, {"dry_run": False})]


def test_annotation_copy_mode_routes_source_target_and_output(tmp_path, monkeypatch):
    source = tmp_path / "source.pdf"
    target = tmp_path / "target.pdf"
    output = tmp_path / "output.pdf"
    source.write_bytes(b"source")
    target.write_bytes(b"target")
    calls = []

    def fake_annotation_copy(source_path, target_path, **kwargs):
        calls.append((Path(source_path), Path(target_path), kwargs))
        return PdfResult(
            path=Path(source_path),
            ok=True,
            output_path=output,
            annotations_copied=3,
        )

    monkeypatch.setattr(cli, "process_pdf_annotation_copy", fake_annotation_copy)

    exit_code = cli.main(
        [
            "--mode",
            "annotation-copy",
            "--output-pdf",
            str(output),
            str(source),
            str(target),
        ]
    )

    assert exit_code == 0
    assert calls == [
        (source, target, {"output_path": output, "dry_run": False})
    ]

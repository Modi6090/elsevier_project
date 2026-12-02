import pymupdf
import pytest

from researchiq.pdf import InvalidPDF, chunks, extract


def test_chunk_overlap_preserves_order():
    assert list(chunks("one two three four five", size=3, overlap=1)) == [
        "one two three", "three four five",
    ]


def test_extracts_real_pdf_and_preserves_page_numbers(tmp_path):
    path = tmp_path / "paper.pdf"
    with pymupdf.open() as document:
        document.set_metadata({"title": "Ice cores", "author": "Alex Rivera; Mina Chen"})
        document.new_page().insert_text((72, 72), "Published 2024\nAbstract\nIce cores preserve gas.\nIntroduction")
        document.new_page().insert_text((72, 72), "Methane records are preserved in trapped bubbles.")
        document.save(path)
    paper = extract(path)
    assert paper.metadata["title"] == "Ice cores"
    assert paper.metadata["year"] == 2024
    assert paper.metadata["abstract"] == "Ice cores preserve gas."
    assert paper.metadata["authors"] == ["Alex Rivera", "Mina Chen"]
    assert paper.passages[-1] == (2, "Methane records are preserved in trapped bubbles.")


def test_rejects_pdf_without_extractable_text(tmp_path):
    path = tmp_path / "empty.pdf"
    with pymupdf.open() as document:
        document.new_page()
        document.save(path)
    with pytest.raises(InvalidPDF, match="no extractable text"):
        extract(path)

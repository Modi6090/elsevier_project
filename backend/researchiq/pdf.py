import re
from dataclasses import dataclass
from pathlib import Path

import pymupdf

DOI = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+", re.IGNORECASE)
ABSTRACT = re.compile(
    r"(?:^|\n)\s*abstract\s*(?:[:—-]\s*|\n)(.+?)"
    r"(?=\n\s*(?:keywords|(?:1\.?\s+)?introduction)\b|$)", re.IGNORECASE | re.DOTALL,
)


class InvalidPDF(ValueError):
    pass


@dataclass
class Paper:
    metadata: dict
    passages: list[tuple[int, str]]


def chunks(value: str, size: int = 170, overlap: int = 35):
    words = value.split()
    for start in range(0, len(words), size - overlap):
        yield " ".join(words[start:start + size])
        if start + size >= len(words):
            break


def extract(path: Path) -> Paper:
    try:
        document = pymupdf.open(path, filetype="pdf")
    except (pymupdf.FileDataError, ValueError) as error:
        raise InvalidPDF("The PDF could not be opened") from error
    with document:
        if document.needs_pass or not 1 <= document.page_count <= 200:
            raise InvalidPDF("Use an unencrypted PDF with 1 to 200 pages")
        passages = []
        first_pages = []
        for index, page in enumerate(document, 1):
            page_text = page.get_text(sort=True).replace("\x00", "")
            if len(page_text) > 120_000:
                raise InvalidPDF("A page exceeds the text extraction limit")
            if index <= 2:
                first_pages.append(page_text)
            passages.extend((index, value) for value in chunks(page_text))
            if len(passages) > 1500:
                raise InvalidPDF("The PDF exceeds the passage limit")
        if not passages:
            raise InvalidPDF("This PDF has no extractable text. Scanned PDFs need OCR first.")
        metadata = document.metadata or {}
        opening = "\n".join(first_pages)
        abstract = ABSTRACT.search(opening)
        front_matter = re.split(
            r"(?im)^\s*(?:\d+\.?\s+)?(?:introduction|references|bibliography)\s*$",
            first_pages[0],
            maxsplit=1,
        )[0]
        doi = DOI.search(metadata.get("subject") or "") or re.search(
            r"(?im)^\s*(?:doi\s*:\s*|https?://(?:dx\.)?doi\.org/)(" + DOI.pattern + ")",
            front_matter,
        )
        doi_value = doi[1] if doi and doi.lastindex else doi[0] if doi else None
        # PDF creation timestamps are not publication dates.
        year = re.search(r"(?:copyright|©|published)\D{0,55}((?:19|20)\d{2})\b", front_matter, re.I)
        title = (metadata.get("title") or "").strip()
        authors = re.split(r"\s*;\s*|\s+and\s+", metadata.get("author") or "", flags=re.I)
        return Paper({
            "title": title.replace("\x00", "")[:500] or None,
            "authors": [author.replace("\x00", "").strip()[:200] for author in authors if author.strip()][:40],
            "abstract": " ".join(abstract[1].split())[:4000] if abstract else None,
            "doi": doi_value.rstrip(".,;)")[:240] if doi_value else None,
            "year": int(year[1]) if year else None,
            "page_count": document.page_count,
        }, passages)

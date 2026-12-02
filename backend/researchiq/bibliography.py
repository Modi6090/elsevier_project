import re


def format_citations(paper):
    authors = "; ".join(paper["authors"])
    title = paper["title"] or ""
    year = str(paper["year"]) if paper["year"] else ""
    candidate = paper["doi"] or ""
    doi = f"https://doi.org/{candidate}" if re.fullmatch(r"10\.\d{4,9}/[-._;()/:A-Z0-9]+", candidate, re.I) else ""
    return {
        "APA": " ".join(part for part in (f"{authors}." if authors else "",
                                          f"({year})." if year else "", f"{title}." if title else "", doi) if part),
        "IEEE": ", ".join(part for part in (authors, f"“{title}”" if title else "", year,
                                              f"doi: {candidate}" if doi else "") if part),
        "MLA": " ".join(part for part in (f"{authors}." if authors else "",
                                          f"“{title}.”" if title else "", f"{year}." if year else "", doi) if part),
    }

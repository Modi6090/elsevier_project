"""Generate two synthetic papers for the ResearchIQ demo using PyMuPDF."""
import sys
from pathlib import Path
from textwrap import fill

import pymupdf

PAPERS = [
    ("Polar Ice Core Methane", "Avery Chen",
     "Ice cores preserve methane in trapped air bubbles.",
     "Methane concentrations remained stable across the samples. The study used gas chromatography."),
    ("Coastal Wetland Methane", "Morgan Rivera",
     "Coastal wetlands emit methane during warm, flooded periods.",
     "The experiment used static chambers. Higher soil temperatures increased methane emissions."),
]

directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("demo")
directory.mkdir(parents=True, exist_ok=True)
for title, author, abstract, results in PAPERS:
    path = directory / f"{title.lower().replace(' ', '-')}.pdf"
    with pymupdf.open() as document:
        document.set_metadata({"title": title, "author": author, "subject": "Synthetic demonstration paper"})
        document.new_page().insert_text((72, 72), f"{title}\n{author}\nPublished 2024\nAbstract\n{abstract}\nIntroduction\nSynthetic demo.")
        document.new_page().insert_text((72, 72), f"Methodology and findings\n{fill(results, 74)}\nLimitations: The sample size was small.")
        document.save(path)
    print(path)

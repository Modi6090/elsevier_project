import re

from .grounding import verified_quotes

CUES = {
    "Methodology": re.compile(
        r"\b(?:we|this (?:work|paper|study))\b.{0,90}\b(?:survey(?:ing|ed)?|review(?:ed|ing)?|"
        r"conduct(?:ed)?|collect(?:ed)?|interview(?:ed)?|evaluat(?:e|ed)|focus on surveying)\b",
        re.I,
    ),
    "Findings": re.compile(
        r"\b(?:we (?:found|observed|show(?:ed)?|(?:also )?highlight|(?:additionally )?provide)|"
        r"(?:our|the) results (?:show|indicate|suggest)|(?:our|the) study found)\b",
        re.I,
    ),
    "Limitations": re.compile(
        r"\b(?:we (?:chose not to|did not|could not|were unable to)|"
        r"(?:this|our) (?:study|work|analysis) (?:was limited|does not|did not)|"
        r"(?:a|one|the main) limitation (?:is|was|of))\b",
        re.I,
    ),
}


def sentences(value):
    for sentence in re.split(r"(?<=[.!?])\s+", value):
        sentence = sentence.strip()
        if 20 <= len(sentence) <= 650:
            yield sentence


def evidence_answer(sources):
    return {
        "status": "supported" if sources else "insufficient",
        "message": "Evidence from your library" if sources else "Insufficient evidence in the retrieved papers.",
        "sources": sources,
    }


def offline_analysis(rows, abstract):
    abstract_sentences = list(sentences(abstract or ""))
    abstract_rows = [row for row in rows if row["page"] <= 2]
    abstract_choices = verified_quotes(abstract_rows, (
        {"id": str(row["chunk_id"]), "quote": sentence}
        for sentence in abstract_sentences
        for row in abstract_rows
        if sentence in row["content"]
    ))
    sections = {"Summary": evidence_answer(abstract_choices[:3])}
    for name, cue in CUES.items():
        sources = [source for source in abstract_choices if cue.search(source["quote"])]
        if not sources:
            sources = verified_quotes(rows, (
                {"id": str(row["chunk_id"]), "quote": sentence}
                for row in rows
                for sentence in sentences(row["content"])
                if cue.search(sentence)
            ))
        sections[name] = evidence_answer(sources[:3])
    return sections

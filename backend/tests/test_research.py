import pytest

from researchiq.bibliography import format_citations
from researchiq.grounding import verified_quotes
from researchiq.providers import DIMENSIONS, MockProvider, ProviderError, vector_literal


def test_mock_embeddings_are_deterministic():
    provider = MockProvider()
    first = provider.embed(["Ice core methane records"])[0]
    assert len(first) == DIMENSIONS
    assert first == provider.embed(["ice core methane records"])[0]
    assert vector_literal(first)


@pytest.mark.parametrize("values", [[0.0] * DIMENSIONS, [float("nan")] * DIMENSIONS, [1.0]])
def test_rejects_unusable_embeddings(values):
    with pytest.raises(ProviderError):
        vector_literal(values)


def test_mock_returns_no_evidence_for_unrelated_question():
    evidence = [{"id": "one", "content": "The polar ice cores recorded methane concentrations."}]
    assert MockProvider().select("What governs underwater corrosion?", evidence) == []
    assert MockProvider().select("What recorded methane concentrations?", evidence)[0]["id"] == "one"


def test_source_fields_come_from_retrieval_and_fabricated_quotes_are_discarded():
    quote = "Methane is preserved in trapped air bubbles."
    rows = [{"chunk_id": "one", "document_id": "paper", "page": 7, "title": "Ice cores", "content": quote}]
    assert verified_quotes(rows, [
        {"id": "another", "quote": quote},
        {"id": "one", "quote": "This sentence was never retrieved."},
        {"id": "one", "quote": quote, "page": 999},
        {"id": "one", "quote": quote},
        {"id": ["one"], "quote": quote},
    ]) == [{"chunk_id": "one", "document_id": "paper", "page": 7, "title": "Ice cores", "quote": quote}]


def test_citations_omit_unknown_fields_and_reject_invalid_doi():
    paper = {"authors": [], "title": "Ice cores", "year": None, "doi": "javascript:alert(1)"}
    assert format_citations(paper) == {"APA": "Ice cores.", "IEEE": "“Ice cores”", "MLA": "“Ice cores.”"}


def test_offline_analysis_cites_survey_abstract_without_keyword_queries():
    from researchiq.paper_analysis import offline_analysis

    abstract = (
        "Generative AI changes the kinds of explanations practitioners need. "
        "To achieve this, we focus on surveying existing lit- erature. "
        "We also highlight new and emerging criteria that explanations should meet. "
        "Due to the extent of prior research, we chose not to delve into evaluating explanations."
    )
    rows = [
        {"chunk_id": "a", "document_id": "paper", "title": "A survey", "page": 1,
         "content": "A survey Abstract " + abstract},
        {"chunk_id": "b", "document_id": "paper", "title": "A survey", "page": 38,
         "content": "References discuss several research questions and open problems."},
    ]
    sections = offline_analysis(rows, abstract)
    for name, phrase in {
        "Summary": "Generative AI", "Methodology": "surveying",
        "Findings": "highlight", "Limitations": "chose not",
    }.items():
        assert sections[name]["status"] == "supported"
        source = sections[name]["sources"][0]
        assert phrase in source["quote"]
        assert source["page"] == 1 and source["chunk_id"] == "a"
        assert source["quote"] in rows[0]["content"]


def test_offline_analysis_does_not_cite_metadata_absent_from_passages():
    from researchiq.paper_analysis import offline_analysis

    sections = offline_analysis([], "We conducted an extensive survey of prior literature.")
    assert all(section["status"] == "insufficient" for section in sections.values())

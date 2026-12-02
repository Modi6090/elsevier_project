from collections import Counter
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from .auth import current_user
from .bibliography import format_citations
from .config import Session
from .documents import owned_document
from .grounding import verified_quotes
from .paper_analysis import evidence_answer, offline_analysis
from .providers import MockProvider, ProviderError, provider, terms, vector_literal

router = APIRouter(prefix="/api")
STOPWORDS = set("""
about after also among and are been before being between both can could did does during each for
from had has have how into its may more most must only other our out over paper per should some
such than that the their them then there these they this those through under use used using was
were what when where which while who will with within would you your
""".split())
ANALYSIS_QUERIES = {
    "Summary": "What research question, contribution and conclusion does this paper report?",
    "Methodology": "What methodology, experimental design, dataset and evaluation does the paper use?",
    "Findings": "What are the main results and key findings reported in the study?",
    "Limitations": "What limitations, threats to validity or caveats do the authors report?",
}


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500, pattern=r"\S")
    limit: int = Field(default=8, ge=1, le=20)
    document_id: UUID | None = None


class CompareRequest(BaseModel):
    document_ids: list[UUID] = Field(min_length=2, max_length=4)


def retrieve(db, owner, request: SearchRequest, ai):
    vector = vector_literal(ai.embed([request.query])[0])
    filters = "AND d.id = :document" if request.document_id else ""
    rows = db.execute(text(f"""
        SELECT c.id AS chunk_id, d.id AS document_id, coalesce(d.title, d.filename) AS title,
               c.page, c.content, 1 - (c.embedding <=> CAST(:embedding AS vector)) AS score
        FROM chunks c JOIN documents d ON d.id = c.document_id
        WHERE d.user_id = :owner AND d.status = 'ready' AND c.embedding_profile = :profile
        {filters}
        ORDER BY c.embedding <=> CAST(:embedding AS vector), c.id LIMIT :limit
    """), {"owner": owner, "document": request.document_id, "profile": ai.profile,
           "embedding": vector, "limit": request.limit}).mappings().all()
    return [dict(row) for row in rows if row["score"] > 0]


def answer(db, owner, request: SearchRequest, ai):
    results = retrieve(db, owner, request, ai)
    evidence = [{"id": str(row["chunk_id"]), "content": row["content"]} for row in results]
    sources = verified_quotes(results, ai.select(request.query, evidence)) if evidence else []
    return evidence_answer(sources)


def check_scope(db, owner, document_id):
    if document_id:
        document = owned_document(db, owner, document_id)
        if document["status"] != "ready":
            raise HTTPException(409, "The paper is still awaiting successful processing")
        return document
    return None


@router.post("/search")
def search(request: SearchRequest, user=Depends(current_user)):
    try:
        with Session.begin() as db:
            check_scope(db, user["id"], request.document_id)
            results = retrieve(db, user["id"], request, provider())
            db.execute(text("INSERT INTO searches (user_id, query) VALUES (:owner, :query)"),
                       {"owner": user["id"], "query": request.query})
    except ProviderError as error:
        raise HTTPException(503, "Search provider unavailable") from error
    return {"results": results}


@router.post("/assistant")
def assistant(request: SearchRequest, user=Depends(current_user)):
    try:
        with Session() as db:
            check_scope(db, user["id"], request.document_id)
            return answer(db, user["id"], request, provider())
    except ProviderError as error:
        raise HTTPException(503, "Answer provider unavailable") from error


@router.get("/history")
def history(limit: int = Query(25, ge=1, le=100), before: int | None = Query(None, ge=1),
            user=Depends(current_user)):
    with Session() as db:
        rows = db.execute(text("""
            SELECT id, query, created_at FROM searches
            WHERE user_id = :owner AND id < COALESCE(CAST(:before AS bigint), 9223372036854775807)
            ORDER BY id DESC LIMIT :limit
        """), {"owner": user["id"], "before": before, "limit": limit + 1}).mappings().all()
    return {"items": [dict(row) for row in rows[:limit]],
            "next_before": rows[limit - 1]["id"] if len(rows) > limit else None}


@router.get("/dashboard")
def dashboard(user=Depends(current_user)):
    with Session() as db:
        counts = db.execute(text("""
            SELECT status, count(*) AS count FROM documents WHERE user_id = :owner GROUP BY status
        """), {"owner": user["id"]}).all()
        rows = db.execute(text("""
            SELECT title, abstract FROM documents WHERE user_id = :owner AND status = 'ready'
            ORDER BY created_at DESC LIMIT 100
        """), {"owner": user["id"]}).all()
    frequencies = Counter()
    for title, abstract in rows:
        frequencies.update(set(terms(f"{title or ''} {abstract or ''}")) - STOPWORDS)
    return {"counts": dict(counts), "topics": [
        {"term": word, "papers": count} for word, count in sorted(
            frequencies.items(), key=lambda value: (-value[1], value[0])
        )[:12]
    ], "analyzed_papers": len(rows)}


@router.post("/documents/{document_id}/analysis")
def analyze(document_id: UUID, user=Depends(current_user)):
    try:
        with Session() as db:
            document = check_scope(db, user["id"], document_id)
            ai = provider()
            if isinstance(ai, MockProvider):
                rows = db.execute(text("""
                    SELECT c.id AS chunk_id, d.id AS document_id, coalesce(d.title, d.filename) AS title,
                           c.page, c.content
                    FROM chunks c JOIN documents d ON d.id = c.document_id
                    WHERE d.user_id = :owner AND d.id = :document AND d.status = 'ready'
                    ORDER BY c.ordinal
                """), {"owner": user["id"], "document": document_id}).mappings().all()
                return {"sections": offline_analysis(rows, document["abstract"])}
            return {"sections": {name: answer(db, user["id"], SearchRequest(query=query,
                document_id=document_id, limit=4), ai) for name, query in ANALYSIS_QUERIES.items()}}
    except ProviderError as error:
        raise HTTPException(503, "Analysis provider unavailable") from error


@router.post("/comparison")
def compare(payload: CompareRequest, user=Depends(current_user)):
    if len(set(payload.document_ids)) != len(payload.document_ids):
        raise HTTPException(422, "Choose distinct papers")
    with Session() as db:
        return {"papers": [owned_document(db, user["id"], document_id)
                           for document_id in payload.document_ids]}



@router.get("/documents/{document_id}/citations")
def citations(document_id: UUID, user=Depends(current_user)):
    with Session() as db:
        return {"citations": format_citations(owned_document(db, user["id"], document_id))}

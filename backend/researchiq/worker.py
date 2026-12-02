import logging
import time
from uuid import uuid4

from redis.exceptions import RedisError
from sqlalchemy import text

from .config import Session, redis, storage
from .pdf import InvalidPDF, extract
from .providers import ProviderError, provider, vector_literal

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)


def claim():
    with Session.begin() as db:
        db.execute(text("""
            UPDATE documents SET status = 'failed', error = 'Processing timed out',
                lease_token = NULL, lease_until = NULL
            WHERE status = 'processing' AND lease_until < now() AND attempts >= 3
        """))
        result = db.execute(text("""
            WITH candidate AS (
                SELECT id FROM documents
                WHERE (status = 'queued' AND available_at <= now())
                   OR (status = 'processing' AND lease_until < now() AND attempts < 3)
                ORDER BY available_at, id LIMIT 1 FOR UPDATE SKIP LOCKED
            )
            UPDATE documents d SET status = 'processing', attempts = attempts + 1,
                lease_token = :token, lease_until = now() + interval '10 minutes'
            FROM candidate WHERE d.id = candidate.id
            RETURNING d.id, d.attempts, d.lease_token
        """), {"token": uuid4()}).mappings().first()
        return dict(result) if result else None


def process(job):
    document = job["id"]
    lease = {"id": document, "token": job["lease_token"]}
    try:
        paper = extract(storage / f"{document}.pdf")
        ai = provider()
        entries = []
        for start in range(0, len(paper.passages), 32):
            batch = paper.passages[start:start + 32]
            vectors = ai.embed([content for _, content in batch])
            for ordinal, ((page, content), vector) in enumerate(zip(batch, vectors, strict=True), start):
                entries.append({
                    "chunk": uuid4(), "document": document, "page": page, "ordinal": ordinal,
                    "content": content, "embedding": vector_literal(vector), "profile": ai.profile,
                })
            with Session.begin() as db:
                valid = db.execute(text("""
                    UPDATE documents SET lease_until = now() + interval '10 minutes'
                    WHERE id = :id AND lease_token = :token
                """), lease).rowcount
                if not valid:
                    return
        with Session.begin() as db:
            changed = db.execute(text("""
                UPDATE documents SET status = 'ready', error = NULL, lease_token = NULL, lease_until = NULL,
                    title = :title, authors = :authors, abstract = :abstract, year = :year,
                    doi = :doi, page_count = :page_count
                WHERE id = :id AND lease_token = :token
            """), {**lease, **paper.metadata}).rowcount
            if changed:
                db.execute(text("""
                    INSERT INTO chunks (id, document_id, page, ordinal, content, embedding, embedding_profile)
                    VALUES (:chunk, :document, :page, :ordinal, :content, CAST(:embedding AS vector), :profile)
                """), entries)
    except Exception as error:
        permanent = isinstance(error, InvalidPDF) or job["attempts"] >= 3
        message = str(error) if isinstance(error, InvalidPDF) else (
            "Embedding provider unavailable" if isinstance(error, ProviderError) else "PDF processing failed"
        )
        log.warning("Document %s attempt %s failed (%s)", document, job["attempts"], type(error).__name__)
        with Session.begin() as db:
            db.execute(text("""
                UPDATE documents SET status = :status, error = :error,
                    available_at = now() + :delay * interval '1 second',
                    lease_token = NULL, lease_until = NULL WHERE id = :id AND lease_token = :token
            """), {**lease, "status": "failed" if permanent else "queued", "error": message,
                   "delay": 5 ** job["attempts"]})


def run():
    while True:
        try:
            job = claim()
            if job:
                process(job)
            else:
                try:
                    redis.blpop("researchiq:ingest", timeout=3)
                except RedisError:
                    time.sleep(3)
        except Exception as error:
            log.error("Worker loop failed (%s)", type(error).__name__)
            time.sleep(5)


if __name__ == "__main__":
    run()

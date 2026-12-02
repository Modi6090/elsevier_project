import logging
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile
from fastapi.responses import FileResponse
from redis.exceptions import RedisError
from sqlalchemy import text

from .auth import current_user
from .config import Session, redis, storage

router = APIRouter(prefix="/api/documents")
log = logging.getLogger(__name__)
MAX_BYTES = 20 * 1024 * 1024
FIELDS = "id, filename, title, authors, abstract, year, doi, status, error, page_count, created_at"


def wake_worker():
    try:
        with redis.pipeline() as pipe:
            pipe.lpush("researchiq:ingest", "wake")
            pipe.ltrim("researchiq:ingest", 0, 15)
            pipe.execute()
    except RedisError:
        log.warning("Ingestion wakeup failed")


def owned_document(db, owner: UUID, document_id: UUID):
    row = db.execute(text(f"SELECT {FIELDS} FROM documents WHERE id = :id AND user_id = :owner"),
                     {"id": document_id, "owner": owner}).mappings().first()
    if row is None:
        raise HTTPException(404, "Paper not found")
    return dict(row)


@router.get("")
def library(limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0, le=10000),
            user=Depends(current_user)):
    with Session() as db:
        rows = db.execute(text(f"""
            SELECT {FIELDS} FROM documents WHERE user_id = :owner
            ORDER BY created_at DESC, id DESC LIMIT :limit OFFSET :offset
        """), {"owner": user["id"], "limit": limit + 1, "offset": offset}).mappings().all()
    return {"items": [dict(row) for row in rows[:limit]],
            "next_offset": offset + limit if len(rows) > limit else None}


@router.post("", status_code=202)
def upload(file: UploadFile, user=Depends(current_user)):
    filename = (file.filename or "").replace("\\", "/").split("/")[-1][:200].replace("\x00", "")
    if not filename.lower().endswith(".pdf") or file.content_type not in {
        "application/pdf", "application/octet-stream"
    }:
        raise HTTPException(415, "Choose a PDF file")
    if file.size is not None and file.size > MAX_BYTES:
        raise HTTPException(413, "PDFs must be 20 MiB or smaller")
    first = file.file.read(64 * 1024)
    if not first.startswith(b"%PDF-"):
        raise HTTPException(415, "The file does not have a valid PDF header")
    document_id = uuid4()
    storage.mkdir(parents=True, exist_ok=True)
    path = storage / f"{document_id}.pdf"
    created = False
    try:
        with path.open("xb") as output:
            created = True
            size = 0
            block = first
            while block:
                size += len(block)
                if size > MAX_BYTES:
                    raise HTTPException(413, "PDFs must be 20 MiB or smaller")
                output.write(block)
                block = file.file.read(64 * 1024)
        with Session.begin() as db:
            db.execute(text("""
                INSERT INTO documents (id, user_id, filename) VALUES (:id, :owner, :filename)
            """), {"id": document_id, "owner": user["id"], "filename": filename})
            document = owned_document(db, user["id"], document_id)
    except Exception:
        if created:
            path.unlink(missing_ok=True)
        raise
    wake_worker()
    return document


@router.get("/{document_id}")
def detail(document_id: UUID, user=Depends(current_user)):
    with Session() as db:
        return owned_document(db, user["id"], document_id)


@router.get("/{document_id}/file")
def original(document_id: UUID, user=Depends(current_user)):
    with Session() as db:
        document = owned_document(db, user["id"], document_id)
    path = storage / f"{document_id}.pdf"
    if not path.is_file():
        raise HTTPException(404, "Original PDF unavailable")
    return FileResponse(path, media_type="application/pdf", filename=document["filename"],
                        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})


@router.delete("/{document_id}", status_code=204)
def delete(document_id: UUID, user=Depends(current_user)):
    with Session.begin() as db:
        removed = db.execute(text("DELETE FROM documents WHERE id = :id AND user_id = :owner"),
                             {"id": document_id, "owner": user["id"]}).rowcount
        if not removed:
            raise HTTPException(404, "Paper not found")
    try:
        (storage / f"{document_id}.pdf").unlink(missing_ok=True)
    except OSError:
        log.exception("Could not remove original for document %s", document_id)
    return Response(status_code=204)


@router.post("/{document_id}/retry", status_code=204)
def retry(document_id: UUID, user=Depends(current_user)):
    with Session.begin() as db:
        changed = db.execute(text("""
            UPDATE documents SET status = 'queued', attempts = 0, available_at = now(), error = NULL
            WHERE id = :id AND user_id = :owner AND status = 'failed'
        """), {"id": document_id, "owner": user["id"]}).rowcount
        if not changed:
            owned_document(db, user["id"], document_id)
            raise HTTPException(409, "Only failed papers can be retried")
    wake_worker()
    return Response(status_code=204)

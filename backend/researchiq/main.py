import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from . import auth, documents, research
from .config import engine, redis
from .security import request_guard

app = FastAPI(title="ResearchIQ", docs_url="/api/docs", openapi_url="/api/openapi.json")
log = logging.getLogger(__name__)


@app.exception_handler(RequestValidationError)
async def invalid_request(_request: Request, error: RequestValidationError):
    # Validation details can include plaintext credentials or private query content.
    items = [{key: item[key] for key in ("loc", "type", "msg")} for item in error.errors()]
    return JSONResponse({"detail": items}, status_code=422)


@app.exception_handler(SQLAlchemyError)
async def database_error(_request: Request, error: SQLAlchemyError):
    log.error("Database operation failed (%s)", type(error).__name__)
    return JSONResponse({"detail": "Database operation failed"}, status_code=503)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/ready")
def readiness():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT CAST('[1]' AS vector)"))
        redis.ping()
    except (SQLAlchemyError, RedisError) as error:
        raise HTTPException(503, "A required dependency is unavailable") from error
    return {"status": "ready"}


app.middleware("http")(request_guard)
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(research.router)

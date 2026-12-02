import hashlib
import os

from fastapi import Request
from redis.exceptions import RedisError
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

from .config import redis

MAX_REQUEST = 21 * 1024 * 1024
WEB_ORIGINS = {
    origin.strip()
    for origin in os.getenv("WEB_ORIGIN", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if origin.strip()
}
RATE_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], 60) end
return count
"""


async def request_guard(request: Request, call_next):
    if not request.url.path.startswith("/api/"):
        return await call_next(request)
    response = await guard_api(request, call_next)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


async def guard_api(request: Request, call_next):
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return await call_next(request)
    origin = request.headers.get("origin")
    fetch_site = request.headers.get("sec-fetch-site")
    if (origin and origin not in WEB_ORIGINS) or (not origin and fetch_site in {"cross-site", "same-site"}):
        return JSONResponse({"detail": "Origin is not allowed"}, status_code=403)
    if "transfer-encoding" in request.headers or (
        request.url.path == "/api/documents" and request.method == "POST"
        and "content-length" not in request.headers
    ):
        return JSONResponse({"detail": "Content length required"}, status_code=411)
    try:
        length = int(request.headers.get("content-length", "0"))
    except ValueError:
        return JSONResponse({"detail": "Invalid content length"}, status_code=400)
    if length < 0 or length > MAX_REQUEST:
        return JSONResponse({"detail": "Request is too large"}, status_code=413)
    # Behind the web proxy, the transport address intentionally limits anonymous traffic as a group.
    address = request.client.host if request.client else "unknown"
    bucket = request.url.path.startswith("/api/auth/")
    key = hashlib.sha256(f"{address}:{bucket}".encode()).hexdigest()
    try:
        count = await run_in_threadpool(redis.eval, RATE_SCRIPT, 1, f"researchiq:rate:{key}")
    except RedisError:
        return JSONResponse({"detail": "Request limiter unavailable"}, status_code=503)
    if count > (20 if bucket else 90):
        return JSONResponse({"detail": "Too many requests"}, status_code=429, headers={"Retry-After": "60"})

    return await call_next(request)

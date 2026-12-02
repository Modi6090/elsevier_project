import hashlib
import os
import secrets
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from .config import Session

router = APIRouter(prefix="/api/auth")
hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
dummy_hash = hasher.hash(secrets.token_hex(32))
cookie_name = "researchiq_session"
lifetime = 7 * 24 * 3600


class Credentials(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=12, max_length=128)


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(request: Request):
    token = request.cookies.get(cookie_name, "")
    if len(token) != 43:
        raise HTTPException(401, "Sign in required")
    with Session() as db:
        user = db.execute(text("""
            SELECT u.id, u.email FROM sessions s JOIN users u ON s.user_id = u.id
            WHERE s.token_hash = :token AND s.expires_at > now()
        """), {"token": digest(token)}).mappings().first()
    if user is None:
        raise HTTPException(401, "Sign in required")
    return dict(user)


def start_session(db, response: Response, user_id: UUID):
    token = secrets.token_urlsafe(32)
    db.execute(text("DELETE FROM sessions WHERE expires_at <= now()"))
    db.execute(text("""
        INSERT INTO sessions (token_hash, user_id, expires_at)
        VALUES (:token, :user, now() + :lifetime * interval '1 second')
    """), {"token": digest(token), "user": user_id, "lifetime": lifetime})
    response.set_cookie(
        cookie_name, token, max_age=lifetime, httponly=True, samesite="lax",
        secure=os.getenv("SESSION_SECURE", "false").lower() == "true",
    )


@router.post("/register", status_code=201)
def register(credentials: Credentials, response: Response):
    user_id = uuid4()
    email = credentials.email.casefold()
    password_hash = hasher.hash(credentials.password)
    try:
        with Session.begin() as db:
            db.execute(text("INSERT INTO users (id, email, password_hash) VALUES (:id, :email, :hash)"),
                       {"id": user_id, "email": email, "hash": password_hash})
            start_session(db, response, user_id)
    except IntegrityError as error:
        raise HTTPException(409, "An account already exists for this email") from error
    return {"id": user_id, "email": email}


@router.post("/login")
def login(credentials: Credentials, response: Response):
    with Session.begin() as db:
        user = db.execute(text("SELECT * FROM users WHERE email = :email"),
                          {"email": credentials.email.casefold()}).mappings().first()
        try:
            hasher.verify(user["password_hash"] if user else dummy_hash, credentials.password)
        except VerificationError as error:
            raise HTTPException(401, "Invalid email or password") from error
        if user is None:
            raise HTTPException(401, "Invalid email or password")
        start_session(db, response, user["id"])
    return {"id": user["id"], "email": user["email"]}


@router.get("/me")
def me(user=Depends(current_user)):
    return user


@router.post("/logout", status_code=204)
def logout(request: Request):
    token = request.cookies.get(cookie_name, "")
    if len(token) == 43:
        with Session.begin() as db:
            db.execute(text("DELETE FROM sessions WHERE token_hash = :token"), {"token": digest(token)})
    response = Response(status_code=204)
    response.delete_cookie(cookie_name)
    return response

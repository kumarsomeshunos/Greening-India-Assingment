"""
Auth routes: register and login.

POST /auth/register  — create a new account
POST /auth/login     — return a JWT for valid credentials
"""

import logging
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import get_conn, dict_cursor
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse

log = logging.getLogger(__name__)
router = APIRouter()


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt(rounds=settings.bcrypt_cost)).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_token(user_id: str, email: str) -> str:
    expiry = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expiry_hours)
    payload = {"user_id": user_id, "email": email, "exp": expiry}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest):
    if not body.name.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "validation failed", "fields": {"name": "is required"}},
        )
    if len(body.password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "validation failed", "fields": {"password": "must be at least 8 characters"}},
        )

    with get_conn() as conn:
        with dict_cursor(conn) as cur:
            cur.execute("SELECT id FROM users WHERE email = %s", (body.email,))
            if cur.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"error": "validation failed", "fields": {"email": "already in use"}},
                )

            cur.execute(
                "INSERT INTO users (name, email, password) VALUES (%s, %s, %s) RETURNING id, name, email",
                (body.name.strip(), body.email, hash_password(body.password)),
            )
            user = dict(cur.fetchone())
            conn.commit()

    log.info("New user registered: %s", body.email)
    token = create_token(str(user["id"]), user["email"])
    return {"token": token, "user": UserResponse(id=str(user["id"]), name=user["name"], email=user["email"])}


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest):
    with get_conn() as conn:
        with dict_cursor(conn) as cur:
            cur.execute("SELECT id, name, email, password FROM users WHERE email = %s", (body.email,))
            user = cur.fetchone()

    if not user or not verify_password(body.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    log.info("User logged in: %s", body.email)
    token = create_token(str(user["id"]), user["email"])
    return {"token": token, "user": UserResponse(id=str(user["id"]), name=user["name"], email=user["email"])}

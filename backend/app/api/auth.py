from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import _public_user, require_user
from app.core.security import create_token, hash_password, verify_password
from app.db import get_connection
from app.schemas import AuthRequest, AuthResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse)
async def register(request: AuthRequest):
    email = request.email.lower()
    password_hash = hash_password(request.password)

    try:
        with get_connection() as connection:
            cursor = connection.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                (email, password_hash),
            )
            user = connection.execute(
                "SELECT id, email, created_at FROM users WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail="An account already exists for this email.",
        ) from exc

    public_user = _public_user(user)
    return {
        "token": create_token(public_user["id"], public_user["email"]),
        "user": public_user,
    }


@router.post("/login", response_model=AuthResponse)
async def login(request: AuthRequest):
    email = request.email.lower()
    with get_connection() as connection:
        user = connection.execute(
            "SELECT id, email, password_hash, created_at FROM users WHERE email = ?",
            (email,),
        ).fetchone()

    if user is None or not verify_password(request.password, user["password_hash"]):
        raise HTTPException(
            status_code=401, detail="Invalid email or password.")

    public_user = _public_user(user)
    return {
        "token": create_token(public_user["id"], public_user["email"]),
        "user": public_user,
    }


@router.get("/me", response_model=UserResponse)
async def me(user: dict[str, object] = Depends(require_user)):
    return user

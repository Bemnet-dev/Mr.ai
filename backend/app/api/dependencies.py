from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import Depends, Header, HTTPException, status

from app.core.security import decode_token
from app.db import get_connection, row_to_dict


def _bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None

    return token


def optional_user(authorization: str | None = Header(default=None)) -> dict[str, Any] | None:
    token = _bearer_token(authorization)
    if not token:
        return None

    payload = decode_token(token)
    if not payload:
        return None

    with get_connection() as connection:
        user = connection.execute(
            "SELECT id, email, created_at FROM users WHERE id = ?",
            (payload["sub"],),
        ).fetchone()

    return row_to_dict(user)


def require_user(user: dict[str, Any] | None = Depends(optional_user)) -> dict[str, Any]:
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication is required.",
        )
    return user


def _public_user(row: sqlite3.Row) -> dict[str, Any]:
    user = row_to_dict(row)
    if user is None:
        raise HTTPException(status_code=500, detail="User row was empty.")
    user.pop("password_hash", None)
    return user


__all__ = ["optional_user", "require_user", "_public_user"]

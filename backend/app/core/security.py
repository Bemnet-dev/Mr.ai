from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from .config import APP_SECRET_KEY

TOKEN_TTL_SECONDS = 60 * 60 * 24 * 7


def _secret() -> bytes:
    return APP_SECRET_KEY.encode("utf-8")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return (
        f"pbkdf2_sha256$120000$"
        f"{base64.urlsafe_b64encode(salt).decode('ascii')}$"
        f"{base64.urlsafe_b64encode(digest).decode('ascii')}"
    )


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, rounds, salt_text, digest_text = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected = base64.urlsafe_b64decode(digest_text.encode("ascii"))
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, int(rounds)
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def create_token(user_id: int, email: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    }
    payload_text = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode("utf-8")
    ).decode("ascii")
    signature = hmac.new(_secret(), payload_text.encode("ascii"), hashlib.sha256)
    signature_text = base64.urlsafe_b64encode(signature.digest()).decode("ascii")
    return f"{payload_text}.{signature_text}"


def decode_token(token: str) -> dict[str, Any] | None:
    try:
        payload_text, signature_text = token.split(".", 1)
        expected_signature = hmac.new(
            _secret(), payload_text.encode("ascii"), hashlib.sha256
        ).digest()
        actual_signature = base64.urlsafe_b64decode(signature_text.encode("ascii"))
        if not hmac.compare_digest(actual_signature, expected_signature):
            return None

        payload = json.loads(
            base64.urlsafe_b64decode(payload_text.encode("ascii")).decode("utf-8")
        )
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except (ValueError, json.JSONDecodeError, TypeError):
        return None

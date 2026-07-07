from __future__ import annotations

import sqlite3
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.api.dependencies import optional_user, require_user, _public_user
from app.core.config import DEFAULT_MODEL
from app.db import get_connection
from app.schemas import ChatDetail, ChatRequest, ChatResponse, ChatSummary
from app.services.openrouter import send_chat, stream_chat

router = APIRouter(prefix="/chats", tags=["chats"])


def _chat_belongs_to_user(connection: sqlite3.Connection, chat_id: int, user_id: int) -> bool:
    row = connection.execute(
        "SELECT id FROM chats WHERE id = ? AND user_id = ?",
        (chat_id, user_id),
    ).fetchone()
    return row is not None


def _title_from_message(message: str) -> str:
    compact = " ".join(message.split())
    if not compact:
        return "New chat"
    return compact[:48]


def _create_chat(connection: sqlite3.Connection, user_id: int, message: str) -> int:
    cursor = connection.execute(
        "INSERT INTO chats (user_id, title, model) VALUES (?, ?, ?)",
        (user_id, _title_from_message(message), DEFAULT_MODEL),
    )
    return int(cursor.lastrowid)


def _load_history(connection: sqlite3.Connection, chat_id: int) -> list[dict[str, str]]:
    rows = connection.execute(
        """
        SELECT role, content
        FROM messages
        WHERE chat_id = ?
        ORDER BY id ASC
        """,
        (chat_id,),
    ).fetchall()
    return [{"role": row["role"], "content": row["content"]} for row in rows]


def _save_message(
    connection: sqlite3.Connection,
    chat_id: int,
    role: str,
    content: str,
) -> None:
    connection.execute(
        "INSERT INTO messages (chat_id, role, content) VALUES (?, ?, ?)",
        (chat_id, role, content),
    )
    connection.execute(
        "UPDATE chats SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (chat_id,),
    )


@router.get("", response_model=list[ChatSummary])
async def list_chats(user: dict[str, Any] = Depends(require_user)):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, title, model, created_at, updated_at
            FROM chats
            WHERE user_id = ?
            ORDER BY updated_at DESC, id DESC
            """,
            (user["id"],),
        ).fetchall()
    return [dict(row) for row in rows]


@router.get("/{chat_id}", response_model=ChatDetail)
async def get_chat(chat_id: int, user: dict[str, Any] = Depends(require_user)):
    with get_connection() as connection:
        chat = connection.execute(
            """
            SELECT id, title, model, created_at, updated_at
            FROM chats
            WHERE id = ? AND user_id = ?
            """,
            (chat_id, user["id"]),
        ).fetchone()
        if chat is None:
            raise HTTPException(status_code=404, detail="Chat not found.")

        messages = connection.execute(
            """
            SELECT id, role, content, created_at
            FROM messages
            WHERE chat_id = ?
            ORDER BY id ASC
            """,
            (chat_id,),
        ).fetchall()

    return {**dict(chat), "messages": [dict(message) for message in messages]}


@router.delete("/{chat_id}", status_code=204)
async def delete_chat(chat_id: int, user: dict[str, Any] = Depends(require_user)):
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM chats WHERE id = ? AND user_id = ?",
            (chat_id, user["id"]),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Chat not found.")
    return None


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, user: dict[str, Any] | None = Depends(optional_user)):
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="Message is required.")

    chat_id = request.chat_id
    history: list[dict[str, str]] | None = None

    try:
        if user:
            with get_connection() as connection:
                if chat_id is not None and not _chat_belongs_to_user(
                    connection, chat_id, user["id"]
                ):
                    raise HTTPException(
                        status_code=404, detail="Chat not found.")
                if chat_id is None:
                    chat_id = _create_chat(connection, user["id"], message)
                history = _load_history(connection, chat_id)
                _save_message(connection, chat_id, "user", message)

        ai_text = await send_chat(message, history)

        if user and chat_id is not None:
            with get_connection() as connection:
                _save_message(connection, chat_id, "assistant", ai_text)

        return {"response": ai_text, "chat_id": chat_id}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    user: dict[str, Any] | None = Depends(optional_user),
):
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="Message is required.")

    chat_id = request.chat_id
    history: list[dict[str, str]] | None = None

    try:
        if user:
            with get_connection() as connection:
                if chat_id is not None and not _chat_belongs_to_user(
                    connection, chat_id, user["id"]
                ):
                    raise HTTPException(
                        status_code=404, detail="Chat not found.")
                if chat_id is None:
                    chat_id = _create_chat(connection, user["id"], message)
                history = _load_history(connection, chat_id)
                _save_message(connection, chat_id, "user", message)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    async def response_stream() -> AsyncIterator[str]:
        assistant_text = ""
        try:
            async for chunk in stream_chat(message, history):
                assistant_text += chunk
                yield chunk
        finally:
            if user and chat_id is not None and assistant_text:
                with get_connection() as connection:
                    _save_message(connection, chat_id,
                                  "assistant", assistant_text)

    headers = {}
    if chat_id is not None:
        headers["X-Chat-Id"] = str(chat_id)

    return StreamingResponse(
        response_stream(),
        media_type="text/plain; charset=utf-8",
        headers=headers,
    )

from __future__ import annotations

from typing import Any, AsyncIterator

import httpx

from app.core.config import DEFAULT_MODEL, OPENROUTER_API_KEY, OPENROUTER_URL


def _headers() -> dict[str, str]:
    if not OPENROUTER_API_KEY:
        raise RuntimeError(
            "OPENROUTER_API_KEY is required. Add it to backend/.env or your environment."
        )

    return {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }


def _messages(message: str, history: list[dict[str, str]] | None) -> list[dict[str, str]]:
    messages = history or []
    if not messages or messages[-1].get("content") != message:
        messages = [*messages, {"role": "user", "content": message}]
    return messages


async def send_chat(message: str, history: list[dict[str, str]] | None = None) -> str:
    payload: dict[str, Any] = {
        "model": DEFAULT_MODEL,
        "messages": _messages(message, history),
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(OPENROUTER_URL, json=payload, headers=_headers())

    if response.status_code >= 400:
        try:
            detail = response.json()
        except ValueError:
            detail = response.text
        raise RuntimeError(f"OpenRouter request failed: {response.status_code} {detail}")

    choices = response.json().get("choices")
    if not choices or not isinstance(choices, list):
        raise RuntimeError("OpenRouter response missing choices")

    content = choices[0].get("message", {}).get("content", "")
    if not isinstance(content, str):
        raise RuntimeError("OpenRouter response content was not a string")

    return content


async def stream_chat(
    message: str,
    history: list[dict[str, str]] | None = None,
) -> AsyncIterator[str]:
    payload: dict[str, Any] = {
        "model": DEFAULT_MODEL,
        "messages": _messages(message, history),
        "stream": True,
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        async with client.stream(
            "POST",
            OPENROUTER_URL,
            json=payload,
            headers=_headers(),
        ) as response:
            if response.status_code >= 400:
                body = await response.aread()
                raise RuntimeError(
                    "OpenRouter stream failed: "
                    f"{response.status_code} {body.decode('utf-8', errors='replace')}"
                )

            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue

                data = line.removeprefix("data: ").strip()
                if data == "[DONE]":
                    break

                try:
                    chunk = httpx.Response(200, content=data).json()
                except ValueError:
                    continue

                choices = chunk.get("choices", [])
                if not choices:
                    continue

                content = choices[0].get("delta", {}).get("content")
                if isinstance(content, str) and content:
                    yield content

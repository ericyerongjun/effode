"""Optional DeepSeek chat calls. The base install never requires a key."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

_ENDPOINT = "https://api.deepseek.com/chat/completions"
_MODEL = "deepseek-flash"
_UNAVAILABLE = "model unavailable: DEEPSEEK_API_KEY is not set"


def api_key() -> str | None:
    """Return the configured key, or None. Never invent a key."""
    value = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    return value or None


def unavailable() -> dict[str, str]:
    return {"status": "unavailable", "detail": _UNAVAILABLE}


def complete(messages: list[dict[str, str]], *, timeout: float = 60) -> str:
    """Call DeepSeek chat completions. Raises ValueError when the model cannot run."""
    key = api_key()
    if key is None:
        raise ValueError(_UNAVAILABLE)
    payload = json.dumps(
        {
            "model": _MODEL,
            "messages": messages,
            "stream": False,
            "thinking": {"type": "disabled"},
        }
    ).encode()
    request = urllib.request.Request(
        _ENDPOINT,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        raise ValueError(f"DeepSeek returned HTTP {exc.code}") from exc
    except urllib.error.URLError as exc:
        raise ValueError(f"DeepSeek request failed: {exc.reason}") from exc
    except (TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError("DeepSeek returned an unreadable response") from exc
    return _content(body)


def _content(body: Any) -> str:
    try:
        content = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("DeepSeek returned an unreadable response") from exc
    if not isinstance(content, str) or not content.strip():
        raise ValueError("DeepSeek returned an empty response")
    return content.strip()

"""Keep private research chats beside a named project vault."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .brainstorm import brainstorm
from .project import Project
from .storage import Storage, _check_writable_root

_MESSAGE_LIMIT = 8_000
_TITLE_LIMIT = 72


class ChatStore:
    """SQLite chat history stored with the project, outside the research tree."""

    def __init__(self, path: Path, storage: Storage) -> None:
        self.path = path
        self.storage = storage
        self.writable = True

    @classmethod
    def open(
        cls,
        project: Project,
        *,
        storage: Storage,
        create: bool = True,
    ) -> ChatStore:
        path = project.record.parent / "chats.sqlite3"
        store = cls(path, storage)
        try:
            _check_writable_root(path.parent, storage)
            store.writable = True
        except ValueError:
            if create:
                raise
            store.writable = False
        if create:
            path.parent.mkdir(parents=True, exist_ok=True)
            store._initialize()
        elif path.exists() and store.writable:
            store._initialize()
        return store

    def list_chats(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, title, created_at, updated_at
                FROM chats
                ORDER BY updated_at DESC, id DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def get(self, chat_id: int) -> dict[str, Any]:
        if not self.path.exists():
            raise ValueError(f"No chat {chat_id}")
        with self._connect() as conn:
            chat = conn.execute(
                "SELECT id, title, created_at, updated_at FROM chats WHERE id = ?",
                (chat_id,),
            ).fetchone()
            if chat is None:
                raise ValueError(f"No chat {chat_id}")
            messages = conn.execute(
                """
                SELECT id, role, content, mode, created_at
                FROM messages
                WHERE chat_id = ?
                ORDER BY id
                """,
                (chat_id,),
            ).fetchall()
        payload = dict(chat)
        payload["messages"] = [dict(row) for row in messages]
        return payload

    def start(self, message: str) -> dict[str, Any]:
        self._require_writable()
        text = _clean_message(message)
        now = _now()
        title = _title(text)
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO chats (title, created_at, updated_at) VALUES (?, ?, ?)",
                (title, now, now),
            )
            chat_id = int(cursor.lastrowid or 0)
            self._append(conn, chat_id, "user", text, now)
            reply = _reply(text, previous=None, question=text, follow_up=False)
            self._append(
                conn, chat_id, "assistant", reply["content"], now, mode=reply["mode"]
            )
            conn.execute(
                "UPDATE chats SET updated_at = ? WHERE id = ?",
                (now, chat_id),
            )
        return self.get(chat_id)

    def reply(self, chat_id: int, message: str) -> dict[str, Any]:
        self._require_writable()
        text = _clean_message(message)
        current = self.get(chat_id)
        previous = _previous_mode(current["messages"])
        question = _chat_question(current["messages"]) or text
        now = _now()
        with self._connect() as conn:
            self._append(conn, chat_id, "user", text, now)
            reply = _reply(text, previous=previous, question=question, follow_up=True)
            self._append(
                conn, chat_id, "assistant", reply["content"], now, mode=reply["mode"]
            )
            conn.execute(
                "UPDATE chats SET updated_at = ? WHERE id = ?",
                (now, chat_id),
            )
        return self.get(chat_id)

    def _require_writable(self) -> None:
        if not self.writable:
            raise ValueError("Choose an output outside the read-only dataset root")
        _check_writable_root(self.path.parent, self.storage)
        if not self.path.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._initialize()

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS chats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    mode TEXT,
                    created_at TEXT NOT NULL
                );
                """
            )

    def _append(
        self,
        conn: sqlite3.Connection,
        chat_id: int,
        role: str,
        content: str,
        created_at: str,
        mode: str | None = None,
    ) -> None:
        conn.execute(
            """
            INSERT INTO messages (chat_id, role, content, mode, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (chat_id, role, content, mode, created_at),
        )

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def _reply(
    message: str, *, previous: str | None, question: str, follow_up: bool
) -> dict[str, str]:
    plan = brainstorm(question, previous=previous, offline=True)
    return {
        "content": _format_reply(
            plan, follow_up=follow_up, note=message, question=question
        ),
        "mode": str(plan["mode"]["mode"]),
    }


def _format_reply(
    plan: dict[str, Any], *, follow_up: bool, note: str, question: str
) -> str:
    parts: list[str] = []
    if follow_up:
        parts.append(f"Noted: {note}")
        parts.append(f"The question in this chat is still: {question}")
        parts.append("This remains a planning scaffold, not a result.")
    else:
        discussion = str(plan.get("discussion") or "").strip()
        if discussion:
            parts.append(discussion)
    guidance = str(plan.get("guidance") or "").strip()
    if guidance:
        parts.append(guidance)
    sections = (
        (("Open choices", "missing_choices"), ("Next steps", "next_steps"))
        if follow_up
        else (
            ("Hypotheses", "hypotheses"),
            ("Controls", "controls"),
            ("Open choices", "missing_choices"),
            ("Next steps", "next_steps"),
        )
    )
    for heading, key in sections:
        items = [str(item).strip() for item in plan.get(key) or [] if str(item).strip()]
        if follow_up and key == "missing_choices":
            items = _remaining_choices(items, note)
        if not items:
            continue
        parts.append(heading)
        parts.extend(f"- {item}" for item in items)
    return "\n".join(parts)


def _remaining_choices(items: list[str], note: str) -> list[str]:
    lowered = note.lower()
    kept: list[str] = []
    for item in items:
        if "metric" in item.lower() and "metric" in lowered:
            continue
        kept.append(item)
    return kept


def _chat_question(messages: list[dict[str, Any]]) -> str | None:
    for message in messages:
        if message.get("role") == "user":
            text = str(message.get("content") or "").strip()
            if text:
                return text
    return None


def _previous_mode(messages: list[dict[str, Any]]) -> str | None:
    for message in reversed(messages):
        mode = message.get("mode")
        if mode in {"mat", "opt"}:
            return str(mode)
    return None


def _clean_message(message: str) -> str:
    text = (message or "").strip()
    if not text:
        raise ValueError("Write a message to start the chat")
    if len(text) > _MESSAGE_LIMIT:
        raise ValueError("Chat messages stay under 8,000 characters")
    return text


def _title(message: str) -> str:
    compact = " ".join(message.split())
    if len(compact) <= _TITLE_LIMIT:
        return compact
    return compact[: _TITLE_LIMIT - 1].rstrip() + "…"


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()

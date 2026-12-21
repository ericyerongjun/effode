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
from .verify import verify_idea

_MESSAGE_LIMIT = 8_000
_TITLE_LIMIT = 72


class ChatStore:
    """SQLite chat history stored with the project, outside the research tree."""

    def __init__(self, path: Path, storage: Storage, root: Path) -> None:
        self.path = path
        self.storage = storage
        self.root = root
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
        store = cls(path, storage, project.root)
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

    def start(self, message: str, mode: str = "auto") -> dict[str, Any]:
        self._require_writable()
        text = _clean_message(message)
        requested = _clean_mode(mode)
        now = _now()
        title = _title(text)
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO chats (title, created_at, updated_at) VALUES (?, ?, ?)",
                (title, now, now),
            )
            chat_id = int(cursor.lastrowid or 0)
            self._append(conn, chat_id, "user", text, now)
            reply = _reply(
                text,
                previous=None,
                question=text,
                follow_up=False,
                mode=requested,
                root=self.root,
            )
            self._append(
                conn, chat_id, "assistant", reply["content"], now, mode=reply["mode"]
            )
            conn.execute(
                "UPDATE chats SET updated_at = ? WHERE id = ?",
                (now, chat_id),
            )
        return self.get(chat_id)

    def reply(self, chat_id: int, message: str, mode: str = "auto") -> dict[str, Any]:
        self._require_writable()
        text = _clean_message(message)
        requested = _clean_mode(mode)
        current = self.get(chat_id)
        previous = _previous_mode(current["messages"])
        question = _chat_question(current["messages"]) or text
        now = _now()
        with self._connect() as conn:
            self._append(conn, chat_id, "user", text, now)
            reply = _reply(
                text,
                previous=previous,
                question=question,
                follow_up=True,
                mode=requested,
                root=self.root,
            )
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
    message: str,
    *,
    previous: str | None,
    question: str,
    follow_up: bool,
    mode: str,
    root: Path,
) -> dict[str, str]:
    files = workspace_files(root)
    plan = brainstorm(
        message if not follow_up else question,
        mode=mode,
        previous=previous,
        offline=True,
    )
    resolved = str(plan["mode"]["mode"])
    if resolved == "opt":
        content = _format_opt(
            plan, follow_up=follow_up, note=message, question=question, files=files
        )
    else:
        content = _format_mat(
            plan,
            follow_up=follow_up,
            note=message,
            question=question,
            claim=message,
        )
    return {"content": content, "mode": resolved}


def _format_mat(
    plan: dict[str, Any],
    *,
    follow_up: bool,
    note: str,
    question: str,
    claim: str,
) -> str:
    parts = ["Mat"]
    checked = _local_check(claim)
    if checked:
        parts.append(checked)
        parts.append("Mat explains and computes. This chat does not modify files.")
        return "\n".join(parts)
    parts.append(_format_reply(plan, follow_up=follow_up, note=note, question=question))
    return "\n".join(part for part in parts if part)


def _format_opt(
    plan: dict[str, Any],
    *,
    follow_up: bool,
    note: str,
    question: str,
    files: list[str],
) -> str:
    parts = [
        "Opt",
        "This is workspace work in the research project.",
        "The chat will not edit method code or private notes.",
    ]
    if follow_up:
        parts.append(f"Noted: {note}")
        parts.append(f"The question in this chat is still: {question}")
    guidance = str(plan.get("guidance") or "").strip()
    if guidance:
        parts.append(guidance)
    parts.append("Workspace")
    if files:
        parts.extend(f"- {name}" for name in files)
    else:
        parts.append("- The research project has no visible files yet.")
    parts.append("Next steps")
    parts.append("- Review the listed files before any approved change.")
    parts.append("- Make approved edits in the research project, not in effode.")
    return "\n".join(parts)


def _local_check(claim: str) -> str | None:
    try:
        result = verify_idea(claim=claim)
    except ValueError:
        return None
    local = result.get("local") or {}
    if local.get("method") in {None, "none"}:
        return None
    detail = str(local.get("detail") or "").strip()
    if local.get("equivalent") is True:
        return f"Local check: equivalent. {detail}".strip()
    if local.get("equivalent") is False:
        return f"Local check: not equivalent. {detail}".strip()
    return f"Local check: {detail}".strip() if detail else None


def workspace_files(root: Path, *, limit: int = 80) -> list[str]:
    if not root.is_dir():
        return []
    found: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if any(part.startswith(".") for part in relative.parts):
            continue
        found.append(relative.as_posix())
        if len(found) >= limit:
            break
    return found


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


def _clean_mode(mode: str) -> str:
    requested = (mode or "auto").strip().lower()
    if requested not in {"auto", "mat", "opt"}:
        raise ValueError("Mode must be auto, mat, or opt")
    return requested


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

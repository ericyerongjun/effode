"""Discover papers and keep a private per-project vault."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import xml.etree.ElementTree as ET
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from importlib import import_module
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from .storage import Storage, _check_writable_root

_Path = str | os.PathLike[str]
_USER_AGENT = "effode (https://github.com/ericyerongjun/effode)"
_ARXIV_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}
_ARXIV_ID = re.compile(
    r"(?:arxiv:)?(?:https?://arxiv.org/(?:abs|pdf)/)?"
    r"(?P<id>(?:\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?/\d{7}))(?:v\d+)?",
    re.IGNORECASE,
)
_ARXIV_STAMP = re.compile(
    r"arxiv:\s*(?P<id>(?:\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?/\d{7}))(?:v\d+)?",
    re.IGNORECASE,
)
_ARXIV_DOI = re.compile(
    r"^10\.48550/arxiv\.(?P<id>(?:\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?/\d{7}))(?:v\d+)?$",
    re.IGNORECASE,
)


def _title_abs(phrase: str) -> str:
    return f'(ti:"{phrase}" OR abs:"{phrase}")'


_WORD = re.compile(r"\w+", re.UNICODE)
_MAX_PDF_BYTES = 50 * 1024 * 1024
_READ_STATUSES = frozenset({"unread", "reading", "read", "archived"})

TOPICS: dict[str, str] = {
    "Agent Memory": " OR ".join(
        _title_abs(term)
        for term in ("agent memory", "memory augmented agent", "memory-augmented")
    ),
    "Self-Evolving Agent": " OR ".join(
        _title_abs(term)
        for term in (
            "self-evolving",
            "self-improvement",
            "self-refine",
            "autonomous agent improvement",
        )
    ),
    "RAG": " OR ".join(
        _title_abs(term)
        for term in (
            "retrieval augmented generation",
            "retrieval-augmented generation",
            "RAG",
        )
    ),
    "Multi-Agent Systems": " OR ".join(
        _title_abs(term) for term in ("multi-agent", "multiagent", "multi agent system")
    ),
    "Transformers": (
        f"{_title_abs('transformer')} AND {_title_abs('attention')} AND cat:cs.LG"
    ),
    "Diffusion Models": " OR ".join(
        _title_abs(term)
        for term in ("diffusion model", "score matching", "denoising diffusion")
    ),
    "Mamba / SSM": " OR ".join(
        _title_abs(term)
        for term in ("mamba", "state space model", "selective state space")
    ),
    "KV Cache": " OR ".join(
        _title_abs(term) for term in ("kv cache", "key-value cache", "attention cache")
    ),
    "Model Acceleration": " OR ".join(
        _title_abs(term)
        for term in (
            "model compression",
            "quantization",
            "pruning",
            "knowledge distillation",
            "inference acceleration",
        )
    ),
    "Graph Neural Networks": " OR ".join(
        _title_abs(term)
        for term in ("graph neural network", "GNN", "graph convolutional")
    ),
    "Reinforcement Learning": " OR ".join(
        _title_abs(term)
        for term in ("reinforcement learning", "policy gradient", "RLHF")
    ),
    "LLM Fine-Tuning": (
        f"({_title_abs('fine-tuning')} AND {_title_abs('language model')}) OR "
        + " OR ".join(
            _title_abs(term) for term in ("LoRA", "instruction tuning", "PEFT")
        )
    ),
    "Convex Optimization": " OR ".join(
        _title_abs(term) for term in ("convex optimization", "convex programming")
    ),
    "High-Dimensional Statistics": (
        f"({_title_abs('high-dimensional')} AND {_title_abs('statistics')}) OR "
        f"{_title_abs('high dimensional statistics')}"
    ),
    "Probability Theory": " OR ".join(
        _title_abs(term)
        for term in ("probability theory", "stochastic process", "martingale")
    ),
    "Linear Algebra": " OR ".join(
        _title_abs(term)
        for term in ("linear algebra", "matrix decomposition", "eigenvalue")
    ),
    "Real Analysis": " OR ".join(
        _title_abs(term)
        for term in ("real analysis", "measure theory", "functional analysis")
    ),
    "Functional Analysis": " OR ".join(
        _title_abs(term)
        for term in ("functional analysis", "Banach space", "Hilbert space")
    ),
    "Mathematical Models": " OR ".join(
        _title_abs(term) for term in ("mathematical model", "mathematical modeling")
    ),
    "Numerical Methods": " OR ".join(
        _title_abs(term)
        for term in ("numerical method", "finite element", "numerical analysis")
    ),
    "Computer Vision": " OR ".join(
        _title_abs(term)
        for term in (
            "computer vision",
            "image recognition",
            "object detection",
            "semantic segmentation",
        )
    ),
    "NLP": " OR ".join(
        _title_abs(term)
        for term in (
            "natural language processing",
            "text classification",
            "named entity recognition",
        )
    ),
    "Multimodal": " OR ".join(
        _title_abs(term)
        for term in ("multimodal", "vision language", "vision-language model")
    ),
}

_KEYWORD_MAP: tuple[tuple[tuple[str, ...], str], ...] = (
    (("memory", "memgpt", "mem0"), "Agent Memory"),
    (("diffusion",), "Diffusion Models"),
    (("mamba", "state space", "ssm"), "Mamba / SSM"),
    (("kv cache", "key-value cache", "key value cache"), "KV Cache"),
    (("convex",), "Convex Optimization"),
    (("graph neural", "gnn"), "Graph Neural Networks"),
    (("transformer", "attention mechanism", "self-attention"), "Transformers"),
    (
        ("reinforcement learning", " rl ", "rlhf", "policy gradient"),
        "Reinforcement Learning",
    ),
    (
        ("statistics", "high-dimensional", "high dimensional"),
        "High-Dimensional Statistics",
    ),
    (
        ("lora", "fine-tuning", "fine tuning", "finetuning", "instruction tuning"),
        "LLM Fine-Tuning",
    ),
    (("retrieval augmented", "retrieval-augmented", "rag"), "RAG"),
    (("multi-agent", "multi agent", "multiagent"), "Multi-Agent Systems"),
    (
        ("computer vision", "image recognition", "object detection", "segmentation"),
        "Computer Vision",
    ),
    (("natural language", "nlp", "text classification", "sentiment"), "NLP"),
    (("multimodal", "vision language", "vision-language"), "Multimodal"),
    (
        ("model compression", "quantization", "pruning", "distillation"),
        "Model Acceleration",
    ),
)


def resolve_vault(
    path: _Path | None = None,
    *,
    config: _Path | None = None,
    storage: Storage | None = None,
) -> Path:
    """Return the vault directory without creating it.

    An explicit path wins. Otherwise ``EFFODE_PAPERS_DIR``, then
    ``$EFFODE_HOME/papers``, then ``results/papers`` from storage settings.
    """
    if path is not None:
        return Path(path).expanduser().resolve()
    env = os.environ.get("EFFODE_PAPERS_DIR")
    if env:
        return Path(env).expanduser().resolve()
    home = os.environ.get("EFFODE_HOME")
    if home:
        return (Path(home).expanduser() / "papers").resolve()
    store = storage or Storage.from_config(config)
    return (store.results / "papers").resolve()


def discover_arxiv(
    *,
    topics: Sequence[str] = (),
    query: str = "",
    max_results: int = 20,
    sort_by: str = "submittedDate",
) -> list[dict[str, Any]]:
    """Search arXiv by named topics and/or a free-text title/abstract query."""
    if max_results < 1 or max_results > 50:
        raise ValueError("Choose max_results from 1 through 50")
    if sort_by not in {"submittedDate", "relevance", "lastUpdatedDate"}:
        raise ValueError("sort_by must be submittedDate, relevance, or lastUpdatedDate")
    parts: list[str] = []
    unknown = [topic for topic in topics if topic not in TOPICS]
    if unknown:
        raise ValueError(
            f"Unknown topic {unknown[0]!r}. Choose from {', '.join(TOPICS)}"
        )
    if topics:
        parts.append(" OR ".join(f"({TOPICS[topic]})" for topic in topics))
    custom = query.strip()
    if custom:
        parts.append(_title_abs(custom.replace('"', "")))
    if not parts:
        raise ValueError("Provide at least one topic or a custom query")
    params = urlencode(
        {
            "search_query": " OR ".join(parts),
            "start": 0,
            "max_results": max_results,
            "sortBy": sort_by,
            "sortOrder": "descending",
        }
    )
    xml = _fetch(f"https://export.arxiv.org/api/query?{params}")
    return [_parse_arxiv_entry(entry) for entry in _arxiv_entries(xml)]


def discover_huggingface(date: str | None = None) -> list[dict[str, Any]]:
    """Fetch Hugging Face daily papers. ``HF_TOKEN`` is optional."""
    if date is not None and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise ValueError("Use a Hugging Face date as YYYY-MM-DD")
    url = "https://huggingface.co/api/daily_papers"
    if date:
        url += f"?{urlencode({'date': date})}"
    headers = {"User-Agent": _USER_AGENT}
    token = os.environ.get("HF_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    payload = json.loads(_fetch(url, headers=headers))
    if not isinstance(payload, list):
        raise ValueError("Hugging Face daily papers returned an unexpected payload")
    papers: list[dict[str, Any]] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        nested = item.get("paper")
        paper = nested if isinstance(nested, dict) else item
        arxiv_id = str(paper.get("id") or "")
        published = str(paper.get("publishedAt") or "")
        authors = [
            str(author.get("name"))
            for author in paper.get("authors") or []
            if isinstance(author, dict) and author.get("name")
        ]
        papers.append(
            {
                "arxiv_id": arxiv_id,
                "title": _collapse(str(paper.get("title") or "")),
                "authors": authors,
                "year": int(published[:4]) if published[:4].isdigit() else None,
                "abstract": _collapse(str(paper.get("summary") or "")),
                "venue": None,
                "doi": None,
                "upvotes": int(item.get("numComments") or 0)
                + int(item.get("totalScore") or 0),
                "hf_page": (
                    f"https://huggingface.co/papers/{arxiv_id}" if arxiv_id else None
                ),
                "published_at": published or None,
            }
        )
    return papers


class Vault:
    """SQLite paper vault stored outside Git, under private research storage."""

    def __init__(self, root: Path, storage: Storage) -> None:
        self.root = root
        self.storage = storage
        self.pdfs = root / "pdfs"
        self.database = root / "vault.sqlite3"
        self.writable = True

    @classmethod
    def open(
        cls,
        path: _Path | None = None,
        *,
        config: _Path | None = None,
        storage: Storage | None = None,
        create: bool = True,
    ) -> Vault:
        store = storage or Storage.from_config(config)
        root = resolve_vault(path, config=config, storage=store)
        vault = cls(root, store)
        try:
            _check_writable_root(root, store)
            vault.writable = True
        except ValueError:
            if create:
                raise
            vault.writable = False
        if create:
            root.mkdir(parents=True, exist_ok=True)
            vault.pdfs.mkdir(exist_ok=True)
            vault._initialize()
        elif vault.database.exists() and vault.writable:
            vault._initialize()
        return vault

    def add_arxiv(self, arxiv_id: str, *, download: bool = True) -> dict[str, Any]:
        self._require_writable()
        clean = normalize_arxiv_id(arxiv_id)
        existing = self._find(arxiv_id=clean)
        if existing:
            raise ValueError(f"Paper with arXiv ID {clean} is already in the vault")
        meta = fetch_arxiv_metadata(clean)
        paper = self._insert(meta)
        if download:
            self._store_pdf_bytes(paper["id"], _download_arxiv_pdf(clean))
            paper = self.get(paper["id"])
        return self._enrich(paper["id"])

    def add_doi(self, doi: str, *, download: bool = True) -> dict[str, Any]:
        self._require_writable()
        clean = doi.strip()
        if not clean:
            raise ValueError("Provide a DOI")
        existing = self._find(doi=clean)
        if existing:
            raise ValueError(f"Paper with DOI {clean} is already in the vault")
        meta = fetch_doi_metadata(clean)
        if meta.get("arxiv_id"):
            duplicate = self._find(arxiv_id=str(meta["arxiv_id"]))
            if duplicate:
                raise ValueError(
                    f"Paper with arXiv ID {meta['arxiv_id']} is already in the vault"
                )
        paper = self._insert(meta)
        arxiv_id = meta.get("arxiv_id")
        if download and isinstance(arxiv_id, str) and arxiv_id:
            self._store_pdf_bytes(paper["id"], _download_arxiv_pdf(arxiv_id))
        return self._enrich(paper["id"])

    def add_pdf(self, path: _Path) -> dict[str, Any]:
        self._require_writable()
        source = Path(path).expanduser().resolve()
        if not source.is_file() or source.suffix.lower() != ".pdf":
            raise ValueError("Choose an existing PDF file")
        data = source.read_bytes()
        if not data.startswith(b"%PDF-"):
            raise ValueError("The selected file is not a PDF")
        text, _pages = extract_pdf_text(source)
        arxiv_id = _pdf_arxiv_id(source, text)
        if arxiv_id:
            existing = self._find(arxiv_id=arxiv_id)
            if existing:
                raise ValueError(
                    f"Paper with arXiv ID {arxiv_id} is already in the vault"
                )
            try:
                meta = fetch_arxiv_metadata(arxiv_id)
            except ValueError:
                meta = _pdf_metadata(source, text, arxiv_id)
        else:
            meta = _pdf_metadata(source, text, None)
        paper = self._insert({**meta, "body": text})
        self._store_pdf_bytes(paper["id"], data)
        return self._enrich(paper["id"])

    def list_papers(
        self,
        *,
        search: str | None = None,
        year_min: int | None = None,
        year_max: int | None = None,
        read_status: str | None = None,
        starred: bool | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        if not self.database.exists():
            return []
        if limit < 1 or offset < 0:
            raise ValueError("limit must be positive and offset cannot be negative")
        clauses: list[str] = []
        params: list[Any] = []
        if search:
            clauses.append(
                "p.id IN (SELECT CAST(paper_id AS INTEGER) FROM papers_fts "
                "WHERE papers_fts MATCH ?)"
            )
            params.append(_fts_query(search))
        if year_min is not None:
            clauses.append("p.year >= ?")
            params.append(year_min)
        if year_max is not None:
            clauses.append("p.year <= ?")
            params.append(year_max)
        if read_status:
            if read_status not in _READ_STATUSES:
                raise ValueError(
                    "read_status must be unread, reading, read, or archived"
                )
            clauses.append("p.read_status = ?")
            params.append(read_status)
        if starred is not None:
            clauses.append("p.starred = ?")
            params.append(1 if starred else 0)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT p.* FROM papers p {where} "
                "ORDER BY p.added_at DESC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
            return [self._paper(conn, row, detail=False) for row in rows]

    def search(self, query: str, *, limit: int = 50) -> list[dict[str, Any]]:
        return self.list_papers(search=query, limit=limit)

    def get(self, paper_id: int) -> dict[str, Any]:
        if not self.database.exists():
            raise ValueError(f"Paper {paper_id} was not found")
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM papers WHERE id = ?", (paper_id,)
            ).fetchone()
            if row is None:
                raise ValueError(f"Paper {paper_id} was not found")
            return self._paper(conn, row, detail=True)

    def update(self, paper_id: int, **fields: Any) -> dict[str, Any]:
        self._require_writable()
        allowed = {
            "title",
            "read_status",
            "starred",
            "year",
            "venue",
            "abstract",
            "authors",
        }
        updates = {key: value for key, value in fields.items() if key in allowed}
        if "read_status" in updates and updates["read_status"] not in _READ_STATUSES:
            raise ValueError("read_status must be unread, reading, read, or archived")
        if "starred" in updates:
            updates["starred"] = 1 if updates["starred"] else 0
        if "authors" in updates:
            updates["authors"] = json.dumps(list(updates["authors"]))
        if not updates:
            return self.get(paper_id)
        assignments = ", ".join(f"{key} = ?" for key in updates)
        with self._connect() as conn:
            changed = conn.execute(
                f"UPDATE papers SET {assignments} WHERE id = ?",
                [*updates.values(), paper_id],
            ).rowcount
            if not changed:
                raise ValueError(f"Paper {paper_id} was not found")
            self._refresh_fts(conn, paper_id)
        return self.get(paper_id)

    def add_note(
        self,
        paper_id: int,
        content: str,
        *,
        highlight: str | None = None,
        page: int | None = None,
    ) -> dict[str, Any]:
        self._require_writable()
        text = content.strip()
        if not text:
            raise ValueError("Note content cannot be empty")
        self.get(paper_id)
        now = _now()
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO notes (paper_id, content, highlight_text, page_number, "
                "created_at) VALUES (?, ?, ?, ?, ?)",
                (paper_id, text, highlight, page, now),
            )
            note_id = int(cursor.lastrowid or 0)
            self._refresh_fts(conn, paper_id)
            row = conn.execute(
                "SELECT * FROM notes WHERE id = ?", (note_id,)
            ).fetchone()
        return dict(row)

    def create_collection(
        self, name: str, description: str | None = None
    ) -> dict[str, Any]:
        self._require_writable()
        label = name.strip()
        if not label:
            raise ValueError("Collection name cannot be empty")
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO collections (name, description, created_at) "
                "VALUES (?, ?, ?)",
                (label, description, _now()),
            )
            collection_id = int(cursor.lastrowid or 0)
        return self.get_collection(collection_id)

    def list_collections(self) -> list[dict[str, Any]]:
        if not self.database.exists():
            return []
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT c.*, COUNT(cp.paper_id) AS paper_count FROM collections c "
                "LEFT JOIN collection_papers cp ON cp.collection_id = c.id "
                "GROUP BY c.id ORDER BY c.created_at DESC"
            ).fetchall()
            return [dict(row) for row in rows]

    def get_collection(self, collection_id: int) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM collections WHERE id = ?", (collection_id,)
            ).fetchone()
            if row is None:
                raise ValueError(f"Collection {collection_id} was not found")
            papers = conn.execute(
                "SELECT p.* FROM papers p JOIN collection_papers cp "
                "ON cp.paper_id = p.id WHERE cp.collection_id = ?",
                (collection_id,),
            ).fetchall()
            result = dict(row)
            result["papers"] = [
                self._paper(conn, paper, detail=False) for paper in papers
            ]
            result["paper_count"] = len(result["papers"])
            return result

    def add_to_collection(self, collection_id: int, paper_id: int) -> dict[str, Any]:
        self._require_writable()
        self.get(paper_id)
        self.get_collection(collection_id)
        with self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO collection_papers (collection_id, paper_id) "
                "VALUES (?, ?)",
                (collection_id, paper_id),
            )
        return self.get_collection(collection_id)

    def categorize(self, paper_id: int) -> dict[str, Any]:
        self._require_writable()
        paper = self.get(paper_id)
        tags = categorize_paper(str(paper["title"]), str(paper.get("abstract") or ""))
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM paper_tags WHERE paper_id = ? AND tag_id IN "
                "(SELECT id FROM tags WHERE source = 'ai')",
                (paper_id,),
            )
            for name in tags:
                tag_id = self._tag(conn, name, "ai")
                conn.execute(
                    "INSERT OR IGNORE INTO paper_tags (paper_id, tag_id) VALUES (?, ?)",
                    (paper_id, tag_id),
                )
            conn.execute(
                "UPDATE papers SET categorization_status = 'done' WHERE id = ?",
                (paper_id,),
            )
        return self.get(paper_id)

    def explain(self, paper_id: int) -> dict[str, Any]:
        self._require_writable()
        paper = self.get(paper_id)
        text = explain_paper(
            str(paper["title"]),
            list(paper.get("authors") or []),
            str(paper.get("abstract") or ""),
            pdf_path=paper.get("pdf_path"),
        )
        with self._connect() as conn:
            conn.execute(
                "UPDATE papers SET explanation = ?, explanation_status = 'done' "
                "WHERE id = ?",
                (text, paper_id),
            )
        return self.get(paper_id)

    def imported_arxiv_ids(self) -> set[str]:
        if not self.database.exists():
            return set()
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT arxiv_id FROM papers WHERE arxiv_id IS NOT NULL"
            ).fetchall()
        return {str(row["arxiv_id"]) for row in rows}

    def _require_writable(self) -> None:
        _check_writable_root(self.root, self.storage)

    def _enrich(self, paper_id: int) -> dict[str, Any]:
        self.categorize(paper_id)
        return self.explain(paper_id)

    def _insert(self, data: Mapping[str, Any]) -> dict[str, Any]:
        title = str(data.get("title") or "").strip()
        if not title:
            raise ValueError("Paper metadata needs a title")
        authors = data.get("authors") or []
        if not isinstance(authors, list):
            authors = []
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO papers (title, authors, year, venue, abstract, body, "
                "pdf_path, arxiv_id, doi, added_at, read_status, citation_count, "
                "starred, categorization_status, explanation_status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'unread', ?, 0, 'pending', "
                "'pending')",
                (
                    title,
                    json.dumps([str(author) for author in authors]),
                    data.get("year"),
                    data.get("venue"),
                    data.get("abstract") or "",
                    data.get("body") or "",
                    data.get("pdf_path"),
                    data.get("arxiv_id"),
                    data.get("doi"),
                    _now(),
                    int(data.get("citation_count") or 0),
                ),
            )
            paper_id = int(cursor.lastrowid or 0)
            self._refresh_fts(conn, paper_id)
        return self.get(paper_id)

    def _store_pdf_bytes(self, paper_id: int, data: bytes | None) -> None:
        if not data:
            return
        if len(data) > _MAX_PDF_BYTES:
            raise ValueError("PDF exceeds the 50 MiB vault limit")
        if not data.startswith(b"%PDF-"):
            return
        destination = self.pdfs / f"{paper_id}.pdf"
        destination.write_bytes(data)
        body, _pages = extract_pdf_text(destination)
        with self._connect() as conn:
            conn.execute(
                "UPDATE papers SET pdf_path = ?, body = CASE WHEN ? != '' THEN ? "
                "ELSE body END WHERE id = ?",
                (str(destination), body, body, paper_id),
            )
            self._refresh_fts(conn, paper_id)

    def _find(
        self, *, arxiv_id: str | None = None, doi: str | None = None
    ) -> dict[str, Any] | None:
        if not self.database.exists():
            return None
        with self._connect() as conn:
            if arxiv_id:
                row = conn.execute(
                    "SELECT * FROM papers WHERE arxiv_id = ?", (arxiv_id,)
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM papers WHERE doi = ?", (doi,)
                ).fetchone()
            return self._paper(conn, row, detail=False) if row else None

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS papers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    authors TEXT NOT NULL DEFAULT '[]',
                    year INTEGER,
                    venue TEXT,
                    abstract TEXT,
                    body TEXT,
                    pdf_path TEXT,
                    arxiv_id TEXT UNIQUE,
                    doi TEXT UNIQUE,
                    added_at TEXT NOT NULL,
                    read_status TEXT NOT NULL DEFAULT 'unread',
                    citation_count INTEGER DEFAULT 0,
                    starred INTEGER NOT NULL DEFAULT 0,
                    categorization_status TEXT NOT NULL DEFAULT 'pending',
                    explanation TEXT,
                    explanation_status TEXT NOT NULL DEFAULT 'pending'
                );
                CREATE TABLE IF NOT EXISTS tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    source TEXT NOT NULL DEFAULT 'manual'
                );
                CREATE TABLE IF NOT EXISTS paper_tags (
                    paper_id INTEGER NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
                    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
                    PRIMARY KEY (paper_id, tag_id)
                );
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    paper_id INTEGER NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
                    content TEXT NOT NULL,
                    highlight_text TEXT,
                    page_number INTEGER,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS collections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS collection_papers (
                    collection_id INTEGER NOT NULL REFERENCES collections(id)
                        ON DELETE CASCADE,
                    paper_id INTEGER NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
                    PRIMARY KEY (collection_id, paper_id)
                );
                CREATE VIRTUAL TABLE IF NOT EXISTS papers_fts USING fts5(
                    paper_id UNINDEXED,
                    title,
                    abstract,
                    body,
                    notes
                );
                """
            )

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.database)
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

    def _paper(
        self, conn: sqlite3.Connection, row: sqlite3.Row, *, detail: bool
    ) -> dict[str, Any]:
        paper = dict(row)
        paper["authors"] = _authors(paper.get("authors"))
        paper["starred"] = bool(paper.get("starred"))
        paper["tags"] = [
            dict(tag)
            for tag in conn.execute(
                "SELECT t.* FROM tags t JOIN paper_tags pt ON pt.tag_id = t.id "
                "WHERE pt.paper_id = ? ORDER BY t.name",
                (paper["id"],),
            )
        ]
        if detail:
            paper["notes"] = [
                dict(note)
                for note in conn.execute(
                    "SELECT * FROM notes WHERE paper_id = ? ORDER BY created_at DESC",
                    (paper["id"],),
                )
            ]
        return paper

    def _refresh_fts(self, conn: sqlite3.Connection, paper_id: int) -> None:
        row = conn.execute(
            "SELECT title, abstract, body FROM papers WHERE id = ?", (paper_id,)
        ).fetchone()
        if row is None:
            conn.execute("DELETE FROM papers_fts WHERE paper_id = ?", (str(paper_id),))
            return
        notes = conn.execute(
            "SELECT content FROM notes WHERE paper_id = ?", (paper_id,)
        ).fetchall()
        conn.execute("DELETE FROM papers_fts WHERE paper_id = ?", (str(paper_id),))
        conn.execute(
            "INSERT INTO papers_fts (paper_id, title, abstract, body, notes) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                str(paper_id),
                row["title"] or "",
                row["abstract"] or "",
                row["body"] or "",
                " ".join(note["content"] for note in notes),
            ),
        )

    def _tag(self, conn: sqlite3.Connection, name: str, source: str) -> int:
        row = conn.execute("SELECT id FROM tags WHERE name = ?", (name,)).fetchone()
        if row:
            return int(row["id"])
        cursor = conn.execute(
            "INSERT INTO tags (name, source) VALUES (?, ?)", (name, source)
        )
        return int(cursor.lastrowid or 0)


def normalize_arxiv_id(value: str) -> str:
    match = _ARXIV_ID.search(value.strip())
    if not match:
        raise ValueError(f"Unrecognized arXiv ID: {value}")
    return match.group("id")


def fetch_arxiv_metadata(arxiv_id: str) -> dict[str, Any]:
    clean = normalize_arxiv_id(arxiv_id)
    xml = _fetch("https://export.arxiv.org/api/query?" + urlencode({"id_list": clean}))
    entries = _arxiv_entries(xml)
    if not entries:
        raise ValueError(f"No arXiv entry found for {clean}")
    meta = _parse_arxiv_entry(entries[0])
    if not meta["arxiv_id"]:
        meta["arxiv_id"] = clean
    return meta


def fetch_doi_metadata(doi: str) -> dict[str, Any]:
    clean = doi.strip()
    arxiv = _ARXIV_DOI.fullmatch(clean)
    if arxiv:
        # arXiv DOIs are registered with DataCite, so Crossref returns 404.
        meta = fetch_arxiv_metadata(arxiv.group("id"))
        meta["doi"] = clean
        return meta
    payload = json.loads(
        _fetch(
            f"https://api.crossref.org/works/{quote(clean)}",
            headers={"User-Agent": _USER_AGENT},
        )
    )
    work = payload.get("message") if isinstance(payload, dict) else None
    if not isinstance(work, dict):
        raise ValueError(f"Crossref returned no work for DOI {doi}")
    titles = work.get("title") or []
    authors = []
    for author in work.get("author") or []:
        if not isinstance(author, dict):
            continue
        name = f"{author.get('given', '')} {author.get('family', '')}".strip()
        if name:
            authors.append(name)
    year = None
    for key in ("published-print", "published-online", "issued"):
        parts = (work.get(key) or {}).get("date-parts") or [[]]
        if parts and parts[0]:
            year = int(parts[0][0])
            break
    container = work.get("container-title") or []
    abstract = re.sub(r"<[^>]+>", "", str(work.get("abstract") or "")).strip()
    arxiv_id = None
    for link in work.get("link") or []:
        url = str((link or {}).get("URL") or "")
        found = _arxiv_from_text(url)
        if found:
            arxiv_id = found
            break
    return {
        "title": titles[0] if titles else "Unknown",
        "authors": authors,
        "year": year,
        "venue": container[0] if container else None,
        "abstract": abstract,
        "doi": clean,
        "arxiv_id": arxiv_id,
        "citation_count": int(work.get("is-referenced-by-count") or 0),
    }


def extract_pdf_text(path: Path, *, max_pages: int = 30) -> tuple[str, int]:
    try:
        reader_cls = import_module("pypdf").PdfReader
    except ImportError:
        return "", 0
    try:
        reader = reader_cls(str(path))
        pages = list(reader.pages[:max_pages])
        text = "\n".join((page.extract_text() or "") for page in pages)
        return text, len(reader.pages)
    except Exception:
        return "", 0


def keyword_tags(title: str, abstract: str) -> list[str]:
    text = f"{title} {abstract}".lower()
    found: list[str] = []
    for keywords, topic in _KEYWORD_MAP:
        if (
            any(_keyword_hit(text, keyword) for keyword in keywords)
            and topic not in found
        ):
            found.append(topic)
    return found[:5]


def _keyword_hit(text: str, keyword: str) -> bool:
    needle = keyword.strip().lower()
    if not needle:
        return False
    if " " in needle or "-" in needle:
        return needle in text
    return re.search(rf"(?<![a-z0-9]){re.escape(needle)}(?![a-z0-9])", text) is not None


def categorize_paper(title: str, abstract: str) -> list[str]:
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not key or key == "your_key_here":
        return keyword_tags(title, abstract)
    topics = ", ".join(TOPICS)
    prompt = (
        "Given the title and abstract below, return a JSON array of the most "
        f"relevant topics from this list:\n[{topics}]\n\n"
        "Select 1-5 topics. Only return a JSON array. Nothing else.\n\n"
        f"Title: {title}\nAbstract: {abstract}"
    )
    try:
        content = _deepseek(
            key,
            system=(
                "You are a research paper classifier. Return only a JSON array, "
                "no explanation, no markdown."
            ),
            user=prompt,
            temperature=0.1,
            max_tokens=200,
        )
        parsed = json.loads(_strip_fence(content))
        valid = [topic for topic in parsed if topic in TOPICS]
        return valid[:5] if valid else keyword_tags(title, abstract)
    except (ValueError, TypeError, json.JSONDecodeError, OSError):
        return keyword_tags(title, abstract)


def explain_paper(
    title: str,
    authors: Sequence[str],
    abstract: str,
    *,
    pdf_path: str | None = None,
) -> str:
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not key or key == "your_key_here":
        return _fallback_explanation(title, abstract)
    body = ""
    if pdf_path:
        excerpt, _pages = extract_pdf_text(Path(pdf_path), max_pages=6)
        if excerpt.strip():
            body = f"## Paper Body Excerpts\n{excerpt[:6000]}"
    prompt = (
        f"## Paper Title\n{title}\n\n## Authors\n"
        f"{', '.join(authors) if authors else 'Unknown'}\n\n"
        f"## Abstract\n{abstract or '(no abstract available)'}\n\n{body}\n\n"
        "Write a structured Markdown explanation with Overview, Problem, "
        "Contributions, Method, Results, Significance, and Limitations."
    )
    try:
        return _deepseek(
            key,
            system=(
                "You are a research assistant who helps readers understand "
                "academic papers quickly and deeply."
            ),
            user=prompt,
            temperature=0.3,
            max_tokens=2048,
        )
    except (ValueError, OSError):
        return _fallback_explanation(title, abstract)


def _fallback_explanation(title: str, abstract: str) -> str:
    if not abstract:
        return (
            f"### {title}\n\nNo explanation available because the abstract is missing."
        )
    return f"### Overview\n\n{abstract}"


def _download_arxiv_pdf(arxiv_id: str) -> bytes | None:
    try:
        data = _fetch(
            f"https://arxiv.org/pdf/{normalize_arxiv_id(arxiv_id)}",
            timeout=60,
            limit=_MAX_PDF_BYTES,
        )
    except ValueError:
        return None
    return data if data.startswith(b"%PDF-") else None


def _fetch(
    url: str,
    *,
    headers: Mapping[str, str] | None = None,
    data: bytes | None = None,
    timeout: float = 30,
    limit: int = 8 * 1024 * 1024,
) -> bytes:
    request = Request(
        url,
        data=data,
        headers={"User-Agent": _USER_AGENT, **dict(headers or {})},
        method="POST" if data is not None else "GET",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            chunks: list[bytes] = []
            size = 0
            while True:
                chunk = response.read(64 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > limit:
                    raise ValueError(f"Response from {url} exceeds the size limit")
                chunks.append(chunk)
            return b"".join(chunks)
    except HTTPError as exc:
        raise ValueError(f"Request failed ({exc.code}) for {url}") from exc
    except URLError as exc:
        raise ValueError(f"Cannot reach {url}: {exc.reason}") from exc


def _deepseek(
    key: str,
    *,
    system: str,
    user: str,
    temperature: float,
    max_tokens: int,
) -> str:
    payload = json.dumps(
        {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
    ).encode()
    raw = _fetch(
        "https://api.deepseek.com/chat/completions",
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        data=payload,
        timeout=90,
    )
    body = json.loads(raw)
    try:
        content = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("DeepSeek returned an unexpected payload") from exc
    if not isinstance(content, str) or not content.strip():
        raise ValueError("DeepSeek returned an empty response")
    return content.strip()


def _arxiv_entries(xml: bytes) -> list[ET.Element]:
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise ValueError("arXiv returned invalid XML") from exc
    return list(root.findall("atom:entry", _ARXIV_NS))


def _parse_arxiv_entry(entry: ET.Element) -> dict[str, Any]:
    def text(tag: str) -> str:
        element = entry.find(tag, _ARXIV_NS)
        return element.text.strip() if element is not None and element.text else ""

    published = text("atom:published")
    identifier = text("atom:id")
    arxiv_id = ""
    if identifier:
        try:
            arxiv_id = normalize_arxiv_id(identifier)
        except ValueError:
            arxiv_id = identifier.rsplit("/abs/", 1)[-1]
    authors = [
        name.text.strip()
        for author in entry.findall("atom:author", _ARXIV_NS)
        if (name := author.find("atom:name", _ARXIV_NS)) is not None and name.text
    ]
    doi = text("arxiv:doi")
    return {
        "arxiv_id": arxiv_id,
        "title": _collapse(text("atom:title")) or "Unknown",
        "authors": authors,
        "year": int(published[:4]) if published[:4].isdigit() else None,
        "abstract": _collapse(text("atom:summary")),
        "venue": text("arxiv:journal_ref") or None,
        "doi": doi or None,
    }


def _pdf_metadata(path: Path, text: str, arxiv_id: str | None) -> dict[str, Any]:
    title = path.stem.replace("-", " ").replace("_", " ").strip() or "Untitled PDF"
    for line in (part.strip() for part in text.splitlines()):
        if 10 < len(line) < 300:
            title = line
            break
    return {
        "title": title,
        "authors": [],
        "year": None,
        "venue": None,
        "abstract": "",
        "arxiv_id": arxiv_id,
        "doi": None,
        "citation_count": 0,
        "body": text,
    }


def _arxiv_from_text(text: str) -> str | None:
    match = _ARXIV_ID.search(text)
    if not match:
        return None
    try:
        return normalize_arxiv_id(match.group(0))
    except ValueError:
        return None


def _pdf_arxiv_id(path: Path, text: str) -> str | None:
    from_name = _arxiv_from_text(path.stem)
    if from_name:
        return from_name
    stamp = _ARXIV_STAMP.search(text[:4000])
    if stamp is None:
        return None
    try:
        return normalize_arxiv_id(stamp.group("id"))
    except ValueError:
        return None


def _authors(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return []
        if isinstance(parsed, list):
            return [str(item) for item in parsed]
    return []


def _fts_query(text: str) -> str:
    tokens = _WORD.findall(text)
    if not tokens:
        raise ValueError("Search query needs at least one word")
    return " AND ".join(f'"{token}"' for token in tokens)


def _collapse(text: str) -> str:
    return " ".join(text.split())


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def _strip_fence(content: str) -> str:
    text = content.strip().strip("`").strip()
    if text.startswith("json"):
        text = text[4:].strip()
    return text

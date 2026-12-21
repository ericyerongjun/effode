"""Localhost research interface over the same project, paper, and check APIs."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .brainstorm import brainstorm
from .chats import ChatStore
from .papers import Vault, discover_arxiv, discover_huggingface
from .project import Project
from .storage import Storage
from .verify import verify_idea

_LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1"})


def serve(
    project: Project,
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    config: str | None = None,
) -> None:
    """Serve the research interface on a loopback address until interrupted."""
    if host not in _LOOPBACK:
        raise ValueError("The research interface binds only to a loopback address")
    server = make_server(project, host=host, port=port, config=config)
    print(f"http://{host}:{server.server_address[1]}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def make_server(
    project: Project,
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    config: str | None = None,
    storage: Storage | None = None,
) -> ThreadingHTTPServer:
    if host not in _LOOPBACK:
        raise ValueError("The research interface binds only to a loopback address")
    store = storage or Storage.from_config(config)

    class Handler(_Handler):
        bound = project
        bound_storage = store

    return ThreadingHTTPServer((host, port), Handler)


class _Handler(BaseHTTPRequestHandler):
    bound: Project
    bound_storage: Storage

    def log_message(self, format: str, *args: object) -> None:
        del format, args

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        try:
            self._guard(mutating=False)
            if parsed.path in {"/", "/index.html"}:
                self._bytes(200, _page(), "text/html; charset=utf-8")
                return
            if parsed.path == "/favicon.ico":
                self._bytes(204, b"", "image/x-icon")
                return
            if parsed.path == "/api/project":
                self._json(200, self.bound.as_dict())
                return
            if parsed.path == "/api/workspace":
                from .chats import workspace_files

                self._json(
                    200,
                    {
                        "root": str(self.bound.root),
                        "files": workspace_files(self.bound.root),
                    },
                )
                return
            if parsed.path == "/api/catalog":
                from dataclasses import asdict

                from .catalog import list_entries

                query = parse_qs(parsed.query).get("q", [""])[0]
                entries = [asdict(entry) for entry in list_entries(search=query)]
                self._json(200, {"entries": entries, "count": len(entries)})
                return
            if parsed.path == "/api/runs":
                from .project import list_runs

                self._json(200, {"runs": list_runs(self.bound)})
                return
            if parsed.path == "/api/paths":
                storage = self.bound_storage
                self._json(
                    200,
                    {
                        "datasets": str(storage.datasets),
                        "cache": str(storage.cache),
                        "results": str(storage.results),
                        "intermediates": str(storage.intermediates),
                        "tmp": str(storage.tmp),
                        "datasets_read_only": storage.datasets_read_only,
                    },
                )
                return
            if parsed.path == "/api/chats":
                store = ChatStore.open(
                    self.bound, storage=self.bound_storage, create=False
                )
                self._json(200, {"chats": store.list_chats()})
                return
            if parsed.path.startswith("/api/chats/"):
                chat_id = int(parsed.path.rsplit("/", 1)[-1])
                store = ChatStore.open(
                    self.bound, storage=self.bound_storage, create=False
                )
                self._json(200, store.get(chat_id))
                return
            if parsed.path == "/api/papers":
                vault = Vault.open(
                    self.bound.vault, storage=self.bound_storage, create=False
                )
                query = parse_qs(parsed.query).get("q", [""])[0].strip()
                papers = vault.search(query) if query else vault.list_papers()
                self._json(200, {"papers": papers, "vault": str(vault.root)})
                return
            if parsed.path == "/api/collections":
                vault = Vault.open(
                    self.bound.vault, storage=self.bound_storage, create=False
                )
                self._json(200, {"collections": vault.list_collections()})
                return
            if parsed.path.startswith("/api/collections/"):
                collection_id = int(parsed.path.rsplit("/", 1)[-1])
                vault = Vault.open(
                    self.bound.vault, storage=self.bound_storage, create=False
                )
                self._json(200, vault.get_collection(collection_id))
                return
            if parsed.path.startswith("/api/papers/"):
                paper_id = int(parsed.path.rsplit("/", 1)[-1])
                vault = Vault.open(
                    self.bound.vault, storage=self.bound_storage, create=False
                )
                self._json(200, vault.get(paper_id))
                return
            self._json(404, {"error": "Unknown path"})
        except Exception as exc:
            self._json(400, {"error": str(exc)})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            self._guard(mutating=True)
            payload = self._read_json()
            if parsed.path == "/api/papers/discover":
                source = str(payload.get("source") or "arxiv")
                if source == "huggingface":
                    date = payload.get("date")
                    papers = discover_huggingface(None if date is None else str(date))
                else:
                    papers = discover_arxiv(
                        query=str(payload.get("query") or ""),
                        topics=tuple(payload.get("topics") or ()),
                        max_results=int(payload.get("max_results") or 10),
                    )
                self._json(200, {"source": source, "papers": papers})
                return
            if parsed.path == "/api/papers/add":
                vault = Vault.open(self.bound.vault, storage=self.bound_storage)
                paper = _add_paper(vault, payload)
                self._json(200, paper)
                return
            if parsed.path == "/api/papers/note":
                vault = Vault.open(self.bound.vault, storage=self.bound_storage)
                note = vault.add_note(
                    int(payload["paper_id"]), str(payload.get("content") or "")
                )
                self._json(200, note)
                return
            if parsed.path == "/api/papers/update":
                vault = Vault.open(self.bound.vault, storage=self.bound_storage)
                fields: dict[str, Any] = {}
                if "read_status" in payload:
                    fields["read_status"] = payload.get("read_status")
                if "starred" in payload:
                    fields["starred"] = bool(payload.get("starred"))
                if not fields:
                    raise ValueError("Provide read_status or starred")
                self._json(200, vault.update(int(payload["paper_id"]), **fields))
                return
            if parsed.path == "/api/papers/explain":
                vault = Vault.open(self.bound.vault, storage=self.bound_storage)
                self._json(200, vault.explain(int(payload["paper_id"])))
                return
            if parsed.path == "/api/papers/tag":
                vault = Vault.open(self.bound.vault, storage=self.bound_storage)
                self._json(200, vault.categorize(int(payload["paper_id"])))
                return
            if parsed.path == "/api/collections":
                vault = Vault.open(self.bound.vault, storage=self.bound_storage)
                collection = vault.create_collection(
                    str(payload.get("name") or ""),
                    None
                    if payload.get("description") in {None, ""}
                    else str(payload.get("description")),
                )
                self._json(200, collection)
                return
            if parsed.path == "/api/collections/add":
                vault = Vault.open(self.bound.vault, storage=self.bound_storage)
                self._json(
                    200,
                    vault.add_to_collection(
                        int(payload["collection_id"]), int(payload["paper_id"])
                    ),
                )
                return
            if parsed.path == "/api/chats":
                store = ChatStore.open(self.bound, storage=self.bound_storage)
                self._json(
                    200,
                    store.start(
                        str(payload.get("message") or ""),
                        mode=str(payload.get("mode") or "auto"),
                    ),
                )
                return
            if parsed.path.startswith("/api/chats/"):
                chat_id = int(parsed.path.rsplit("/", 1)[-1])
                store = ChatStore.open(self.bound, storage=self.bound_storage)
                self._json(
                    200,
                    store.reply(
                        chat_id,
                        str(payload.get("message") or ""),
                        mode=str(payload.get("mode") or "auto"),
                    ),
                )
                return
            if parsed.path == "/api/brainstorm":
                self._json(
                    200,
                    brainstorm(
                        str(payload.get("question") or ""),
                        mode=str(payload.get("mode") or "auto"),
                        offline=True,
                    ),
                )
                return
            if parsed.path == "/api/verify":
                self._json(
                    200,
                    verify_idea(
                        left=_optional_text(payload.get("left")),
                        right=_optional_text(payload.get("right")),
                        claim=_optional_text(payload.get("claim")),
                    ),
                )
                return
            self._json(404, {"error": "Unknown path"})
        except Exception as exc:
            self._json(400, {"error": str(exc)})

    def _guard(self, *, mutating: bool) -> None:
        host = (self.headers.get("Host") or "").strip()
        hostname = host.rsplit("%", 1)[0]
        if hostname.startswith("["):
            hostname = hostname[1:].split("]", 1)[0]
        else:
            hostname = hostname.rsplit(":", 1)[0]
        if hostname not in _LOOPBACK:
            raise ValueError("Request host must be loopback")
        if not mutating:
            return
        content_type = (self.headers.get("Content-Type") or "").split(";", 1)[0]
        if content_type.strip().lower() != "application/json":
            raise ValueError("Mutations require application/json")
        origin = self.headers.get("Origin")
        if origin:
            parsed = urlparse(origin)
            if parsed.scheme != "http" or parsed.hostname not in _LOOPBACK:
                raise ValueError("Cross-origin request refused")
            address = self.server.server_address
            if not isinstance(address, tuple):
                raise ValueError("Cross-origin request refused")
            if parsed.port not in {None, int(address[1])}:
                raise ValueError("Cross-origin request refused")
        site = (self.headers.get("Sec-Fetch-Site") or "").lower()
        if site and site not in {"same-origin", "none"}:
            raise ValueError("Cross-origin request refused")

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if length > 1_000_000:
            raise ValueError("Request body is too large")
        raw = self.rfile.read(length) if length else b"{}"
        payload = json.loads(raw.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("JSON body must be an object")
        return payload

    def _json(self, status: int, payload: object) -> None:
        body = json.dumps(payload, default=str).encode("utf-8")
        self._bytes(status, body, "application/json; charset=utf-8")

    def _bytes(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def _add_paper(vault: Vault, payload: dict[str, Any]) -> dict[str, Any]:
    if payload.get("ref"):
        kind, value = classify_paper_ref(str(payload["ref"]))
        if kind == "arxiv":
            return vault.add_arxiv(value)
        return vault.add_doi(value)
    if payload.get("arxiv"):
        return vault.add_arxiv(str(payload["arxiv"]))
    if payload.get("doi"):
        return vault.add_doi(str(payload["doi"]))
    if payload.get("pdf"):
        pdf = str(payload["pdf"]).strip()
        if pdf.lower().startswith(("http://", "https://")):
            kind, value = classify_paper_ref(pdf)
            if kind == "arxiv":
                return vault.add_arxiv(value)
            return vault.add_doi(value)
        return vault.add_pdf(pdf)
    raise ValueError("Provide an arXiv ID, a DOI, or a local PDF path")


def classify_paper_ref(value: str) -> tuple[str, str]:
    """Return ('arxiv'|'doi', value). DOIs stay DOIs even when they contain an arXiv ID."""
    from .papers import normalize_arxiv_id

    text = value.strip()
    if not text:
        raise ValueError("Provide an arXiv ID or a DOI")
    if text.lower().startswith("10."):
        return "doi", text
    try:
        normalize_arxiv_id(text)
    except ValueError:
        if "/" in text:
            return "doi", text
        raise
    return "arxiv", text


def _optional_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _page() -> bytes:
    packaged = files("effode").joinpath("ui.html")
    if packaged.is_file():
        return packaged.read_bytes()
    source = Path(__file__).with_name("ui.html")
    return source.read_bytes()

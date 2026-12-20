"""Localhost research interface over the same project, paper, and check APIs."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .brainstorm import brainstorm
from .papers import Vault, discover_arxiv, discover_huggingface
from .project import Project
from .storage import Storage
from .verify import verify_idea

_LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1"})


def serve(project: Project, *, host: str = "127.0.0.1", port: int = 8765) -> None:
    """Serve the research interface on a loopback address until interrupted."""
    if host not in _LOOPBACK:
        raise ValueError("The research interface binds only to a loopback address")
    server = make_server(project, host=host, port=port)
    print(f"http://{host}:{server.server_address[1]}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def make_server(
    project: Project, *, host: str = "127.0.0.1", port: int = 8765
) -> ThreadingHTTPServer:
    if host not in _LOOPBACK:
        raise ValueError("The research interface binds only to a loopback address")

    class Handler(_Handler):
        bound = project

    return ThreadingHTTPServer((host, port), Handler)


class _Handler(BaseHTTPRequestHandler):
    bound: Project

    def log_message(self, format: str, *args: object) -> None:
        del format, args

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path in {"/", "/index.html"}:
                self._bytes(200, _page(), "text/html; charset=utf-8")
                return
            if parsed.path == "/favicon.ico":
                self._bytes(204, b"", "image/x-icon")
                return
            if parsed.path == "/api/project":
                self._json(200, self.bound.as_dict())
                return
            if parsed.path == "/api/paths":
                storage = Storage.from_config()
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
            if parsed.path == "/api/papers":
                vault = Vault.open(self.bound.vault, create=False)
                query = parse_qs(parsed.query).get("q", [""])[0].strip()
                papers = vault.search(query) if query else vault.list_papers()
                self._json(200, {"papers": papers, "vault": str(vault.root)})
                return
            if parsed.path.startswith("/api/papers/"):
                paper_id = int(parsed.path.rsplit("/", 1)[-1])
                vault = Vault.open(self.bound.vault, create=False)
                self._json(200, vault.get(paper_id))
                return
            self._json(404, {"error": "Unknown path"})
        except Exception as exc:
            self._json(400, {"error": str(exc)})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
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
                vault = Vault.open(self.bound.vault)
                if payload.get("arxiv"):
                    paper = vault.add_arxiv(str(payload["arxiv"]))
                elif payload.get("doi"):
                    paper = vault.add_doi(str(payload["doi"]))
                else:
                    raise ValueError("Provide an arXiv ID or a DOI")
                self._json(200, paper)
                return
            if parsed.path == "/api/papers/note":
                vault = Vault.open(self.bound.vault)
                note = vault.add_note(
                    int(payload["paper_id"]), str(payload.get("content") or "")
                )
                self._json(200, note)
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

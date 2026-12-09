"""Metadata shared by the packaged dataset and baseline indexes."""

from dataclasses import KW_ONLY, dataclass


@dataclass(frozen=True, slots=True)
class Entry:
    id: str
    name: str
    kind: str
    topics: tuple[str, ...]
    description: str
    url: str
    _: KW_ONLY
    revision: str | None = None
    provider: str | None = None
    paths: tuple[str, ...] = ()
    paper: str | None = None
    notes: str = ""
    adapter: str | None = None
    branch: str | None = None

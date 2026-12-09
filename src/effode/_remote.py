"""Read public file metadata and bytes at a fixed upstream revision."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import urlopen

from ._catalog_entry import Entry


@dataclass(frozen=True, slots=True)
class RemoteFile:
    path: str
    size: int | None
    unsupported: str | None = None
    executable: bool = False


def _github(entry: Entry) -> Iterator[RemoteFile]:
    repo = entry.url.removeprefix("https://github.com/")
    url = f"https://api.github.com/repos/{repo}/git/trees/{entry.revision}?recursive=1"
    with urlopen(url, timeout=60) as response:
        tree = json.load(response)
    if tree["truncated"]:
        raise ValueError(
            f"GitHub returned an incomplete tree. Use upstream access at {entry.url}"
        )
    for item in tree["tree"]:
        mode = item["mode"]
        if item["type"] == "tree":
            continue
        issue = None
        if mode not in {"100644", "100755"}:
            issue = {"120000": "symlink", "160000": "submodule"}.get(
                mode, "non-regular file"
            )
        yield RemoteFile(item["path"], item.get("size"), issue, mode == "100755")


def _hub(entry: Entry) -> Iterator[RemoteFile]:
    repo = entry.url.removeprefix("https://huggingface.co/datasets/")
    base = f"https://huggingface.co/api/datasets/{repo}/tree/{entry.revision}"
    url = base + "?recursive=true&limit=1000"
    while True:
        with urlopen(url, timeout=60) as response:
            page = json.load(response)
            link = response.headers.get("Link", "")
        for item in page:
            if item["type"] == "file":
                yield RemoteFile(item["path"], item["size"])
        following = re.search(r'<([^>]+)>;\s*rel="next"', link)
        if not following:
            break
        url = following[1]
        if urlsplit(url).netloc != "huggingface.co" or not url.startswith(base + "?"):
            raise ValueError("Unexpected dataset pagination URL")


def inventory(entry: Entry) -> list[RemoteFile]:
    if entry.provider is None:
        raise ValueError(
            f"{entry.id} requires upstream access at {entry.url}. {entry.notes}"
        )
    if not re.fullmatch("[0-9a-f]{40}", entry.revision or ""):
        raise ValueError(f"{entry.id} has no pinned revision")
    try:
        if entry.provider == "github":
            return list(_github(entry))
        if entry.provider == "huggingface":
            return list(_hub(entry))
        raise ValueError(f"Unsupported provider {entry.provider}")
    except HTTPError as exc:
        raise ValueError(
            f"Cannot list {entry.id} (HTTP {exc.code}). Check public access or rate limits at {entry.url}"
        ) from exc
    except HTTPException as exc:
        raise ValueError(f"Incomplete file listing for {entry.id}") from exc


def download(entry: Entry, item: RemoteFile, target: Path) -> None:
    path = quote(item.path)
    if entry.provider == "github":
        repo = entry.url.removeprefix("https://github.com/")
        url = f"https://raw.githubusercontent.com/{repo}/{entry.revision}/{path}"
    else:
        url = f"{entry.url}/resolve/{entry.revision}/{path}"
    target.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    try:
        with urlopen(url, timeout=60) as response, target.open("xb") as stream:
            while chunk := response.read(1024 * 1024):
                if not size and chunk.startswith(
                    b"version https://git-lfs.github.com/spec/v1"
                ):
                    raise ValueError(
                        f"{item.path} is a Git LFS pointer. Obtain the payload upstream."
                    )
                size += len(chunk)
                if item.size is None or size > item.size:
                    raise ValueError(f"{item.path} exceeds its advertised size")
                stream.write(chunk)
    except (HTTPError, HTTPException) as exc:
        raise ValueError(f"Could not retrieve {entry.id}/{item.path}: {exc}") from exc
    if size != item.size:
        raise ValueError(
            f"Incomplete download of {item.path}: expected {item.size} bytes, received {size}"
        )
    if item.executable:
        target.chmod(target.stat().st_mode | 0o100)

"""Read selected records from the personal library in Zotero Desktop."""

import json
import re
from http.client import HTTPConnection, HTTPException
from typing import Any
from urllib.parse import urlencode


def _get(path: str, **params: str | int) -> Any:
    # A direct connection bypasses proxy settings and never follows redirects.
    connection = HTTPConnection("127.0.0.1", 23119, timeout=15)
    target = "/api/users/0/items/" + path
    if params:
        target += "?" + urlencode(params)
    try:
        connection.request("GET", target, headers={"Zotero-API-Version": "3"})
        with connection.getresponse() as response:
            if response.status == 403:
                raise ValueError(
                    "Enable local API access in Zotero Settings → Advanced."
                )
            if response.status == 404 and path.endswith("/fulltext"):
                raise ValueError(
                    "No indexed text found. Use the attachment key and check indexing in Zotero."
                )
            if response.status != 200:
                raise ValueError(
                    f"Zotero returned HTTP {response.status}. Check the item and local API."
                )
            return json.load(response)
    except (OSError, HTTPException) as exc:
        raise ValueError(
            "Open Zotero Desktop on the machine running effode and enable local API access."
        ) from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError("Expected a JSON response from Zotero Desktop.") from exc
    finally:
        connection.close()


def _key(value: str) -> str:
    if not re.fullmatch("[a-zA-Z0-9]{8}", value):
        raise ValueError("Provide the eight-character Zotero item or attachment key.")
    return value.upper()


def _fields(item: dict[str, Any], *names: str) -> dict[str, Any]:
    # Project only requested bibliographic fields. Other fields can contain
    # private notes, collections, tags and absolute attachment paths.
    data = item["data"]
    return {
        "key": item["key"],
        **{name: data[name] for name in names if data.get(name)},
    }


_SUMMARY = ("itemType", "title", "creators", "date", "DOI")


def search(query: str, limit: int = 10, start: int = 0) -> dict[str, Any]:
    """Search personal Zotero titles, creators and years. Pass next_start to continue."""
    if not query.strip() or not 1 <= limit <= 50 or start < 0:
        raise ValueError(
            "Provide a search term, limit from 1 to 50 and nonnegative start."
        )
    items = _get("top", q=query.strip(), itemType="-note", limit=limit + 1, start=start)
    return {
        "items": [_fields(item, *_SUMMARY) for item in items[:limit]],
        "next_start": start + limit if len(items) > limit else None,
    }


def paper(key: str) -> dict[str, Any]:
    """Read a personal Zotero item by key, including citation metadata and attachment keys."""
    key = _key(key)
    item = _get(key)
    result = _fields(
        item,
        *_SUMMARY,
        "abstractNote",
        "citationKey",
        "publicationTitle",
        "proceedingsTitle",
        "conferenceName",
        "bookTitle",
        "publisher",
        "volume",
        "issue",
        "pages",
        "ISBN",
        "ISSN",
        "url",
    )
    if result.get("itemType") == "attachment":
        attachments = [item]
    else:
        # Desktop searches the parent before expanding its children. A server
        # itemType filter can exclude the parent along with all its attachments.
        attachments = _get(key + "/children")
    result["attachments"] = [
        _fields(child, "title", "contentType")
        for child in attachments
        if child["data"].get("itemType") == "attachment"
    ]
    return result


def text(key: str, offset: int = 0, limit: int = 12000) -> dict[str, Any]:
    """Read indexed text by attachment key. Follow next_offset for more characters.

    The Zotero index can be partial. Character offsets do not identify PDF pages.
    """
    key = _key(key)
    if offset < 0 or not 1 <= limit <= 50000:
        raise ValueError(
            "Use a nonnegative offset and a limit from 1 to 50000 characters."
        )
    data = _get(key + "/fulltext")
    content = data["content"]
    end = offset + limit
    coverage = ("indexedPages", "totalPages", "indexedChars", "totalChars")
    return {
        "key": key,
        "offset": offset,
        "content": content[offset:end],
        "next_offset": end if end < len(content) else None,
        **{field: data[field] for field in coverage if field in data},
    }

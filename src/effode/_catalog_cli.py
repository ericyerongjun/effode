"""Catalog commands for interactive and machine-readable discovery."""

import argparse
import json
from dataclasses import asdict
from typing import Any

from ._catalog_entry import Entry
from .storage import Storage


def configure(parser: argparse.ArgumentParser) -> None:
    commands = parser.add_subparsers(dest="action", required=True)
    listing = commands.add_parser("list", help="Search the installed index offline.")
    listing.add_argument("--kind", choices=("dataset", "baseline"))
    listing.add_argument("--topic", help="Exact topic tag, ignoring case.")
    listing.add_argument(
        "--related-to",
        help="Show linked upstream baselines for a dataset, or datasets for a baseline ID.",
    )
    listing.add_argument(
        "--search", help="Match all words across names, topics and notes.", default=""
    )
    listing.add_argument(
        "--downloadable",
        action="store_true",
        help="Only entries with direct retrieval.",
    )
    listing.add_argument(
        "--markdown", action="store_true", help="Render the browsable resource index."
    )
    listing.add_argument(
        "--brief",
        action="store_true",
        help="With --json, list matches by ID, name, kind, download access and installed adapter support. Use show ID for details.",
    )
    show = commands.add_parser(
        "show",
        help="Inspect sources, terms, suggested paths and adapter availability offline.",
    )
    files = commands.add_parser(
        "files",
        help="Preview selected paths, byte sizes and destination using upstream metadata.",
    )
    files.add_argument(
        "--summary",
        action="store_true",
        help="Omit individual paths for large selections.",
    )
    fetch = commands.add_parser(
        "fetch", help="Save pinned files without installing or executing them."
    )
    for command in (show, files, fetch):
        command.add_argument("id", help="Catalog ID from the list.")
    for command in (files, fetch):
        selection = command.add_mutually_exclusive_group()
        selection.add_argument(
            "--path",
            action="append",
            default=[],
            help="Exact file or directory. Repeat to combine. Omission selects the whole source.",
        )
        selection.add_argument(
            "--suggested",
            action="store_true",
            help="Use the paths listed by show, which may be a partial selection.",
        )
        command.add_argument(
            "--output", help="New destination directory for this selection."
        )
        command.add_argument("--config", help="Read this storage profile.")
    fetch.add_argument(
        "--max-bytes",
        type=int,
        help="Reject larger selections before downloading file contents.",
    )
    for command in (listing, show, files, fetch):
        command.add_argument(
            "--json", action="store_true", help="Print machine-readable output."
        )


def _markdown(entries: list[Entry]) -> str:
    from .catalog import related

    lines = [
        "# Dataset and baseline index",
        "",
        "Browse by task, then use the ID with the [catalog commands](catalog.md). "
        "Direct access retrieves pinned public files. Manual entries link to upstream access instructions. "
        "Related IDs connect upstream work on the same task. Check versions and terms before comparison. "
        "A listing alone makes no claim about execution or reproduction.",
    ]
    for kind, title in (
        ("dataset", "Datasets and benchmarks"),
        ("baseline", "Baseline source code"),
    ):
        group = [entry for entry in entries if entry.kind == kind]
        if not group:
            continue
        lines.extend(
            [
                "",
                f"## {title} ({len(group)})",
                "",
                "| ID and upstream source | Research use and related IDs | Access and constraints |",
                "| --- | --- | --- |",
            ]
        )
        for entry in group:
            access = (
                f"[Direct]({entry.url}/tree/{entry.revision})"
                if entry.provider
                else "Manual"
            )
            if entry.branch:
                access += f" · [adapter](https://github.com/ericyerongjun/effode/tree/{entry.branch})"
            elif entry.adapter:
                access += " · built-in adapter"
            paper = f" · [paper]({entry.paper})" if entry.paper else ""
            name = entry.name.replace("|", "\\|")
            description = entry.description.replace("|", "\\|")
            links = " ".join(f"`{key}`" for key in related(entry.id))
            notes = entry.notes.replace("|", "\\|")
            lines.append(
                f"| `{entry.id}` · [{name}]({entry.url}){paper} | {description} {links} | {access}. {notes} |"
            )
    return "\n".join(lines)


def _display(value: object) -> str:
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in str(value))


def execute(args: argparse.Namespace) -> None:
    from . import catalog

    result: dict[str, Any]
    if args.action == "list":
        if args.brief and (not args.json or args.markdown):
            raise ValueError(
                "--brief requires --json and cannot be combined with --markdown"
            )
        entries = catalog.list_entries(
            kind=args.kind,
            topic=args.topic,
            related_to=args.related_to,
            search=args.search,
            downloadable=args.downloadable,
        )
        if args.brief:
            rows = [catalog._brief(item) for item in entries]
            print(
                json.dumps({"count": len(rows), "entries": rows}, separators=(",", ":"))
            )
        elif args.json:
            print(
                json.dumps({"entries": [catalog.describe(item.id) for item in entries]})
            )
        elif args.markdown:
            print(_markdown(entries))
        else:
            for entry in entries:
                access = "direct" if entry.provider else "manual"
                print(
                    f"{entry.kind:8}  {entry.id:26}  {access}  {entry.name}  [{', '.join(entry.topics)}]"
                )
            print(
                f"{len(entries)} matches. Inspect a resource with effode catalog show ID."
            )
        return
    if args.action == "show":
        result = catalog.describe(args.id)
    else:
        storage = Storage.from_config(args.config)
        if args.action == "files":
            selection = catalog.plan(
                args.id,
                paths=args.path,
                suggested=args.suggested,
                output=args.output,
                storage=storage,
            )
            result = selection.summary()
            result["destination_exists"] = selection.destination.exists()
            result["unsupported_count"] = sum(
                bool(item.unsupported or item.size is None) for item in selection.files
            )
            if not args.summary:
                result["files"] = [asdict(item) for item in selection.files]
        else:
            directory = catalog.fetch(
                args.id,
                paths=args.path,
                suggested=args.suggested,
                output=args.output,
                storage=storage,
                max_bytes=args.max_bytes,
            )
            receipt = directory / ".effode-source.json"
            result = json.loads(receipt.read_text(encoding="utf-8"))
            result["receipt"] = str(receipt)
            if not args.json:
                del result["files"]
    if args.json:
        print(json.dumps(result))
        return
    for key, value in result.items():
        if key == "files":
            for item in value:
                issue = (
                    f"  [unsupported {item['unsupported']}]"
                    if item["unsupported"]
                    else ""
                )
                print(f"{item['size']!s:>12}  {_display(item['path'])}{issue}")
        elif isinstance(value, tuple) and value:
            print(f"{key:20} {', '.join(value)}")
        elif value is not None and value != () and value != "":
            print(f"{key:20} {_display(value)}")

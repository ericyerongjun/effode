"""Paper discovery and vault commands."""

from __future__ import annotations

import argparse
import json
from typing import Any

from .papers import (
    TOPICS,
    Vault,
    discover_arxiv,
    discover_huggingface,
    resolve_vault,
)


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--vault", help="Explicit paper vault directory.")
    parser.add_argument(
        "--project",
        help="Named project whose private vault should be used.",
    )
    parser.add_argument("--config", help="Read this storage profile.")
    commands = parser.add_subparsers(dest="action", required=True)
    json_flag = argparse.ArgumentParser(add_help=False)
    json_flag.add_argument(
        "--json", action="store_true", help="Print machine-readable output."
    )

    discover = commands.add_parser(
        "discover",
        help="Search arXiv or list Hugging Face daily papers.",
        parents=[json_flag],
    )
    discover.add_argument(
        "--source",
        choices=("arxiv", "huggingface"),
        default="arxiv",
        help="Discovery source. Defaults to arXiv.",
    )
    discover.add_argument(
        "--topic",
        action="append",
        default=[],
        help="Named arXiv topic. Repeat to combine. Use papers topics to list names.",
    )
    discover.add_argument(
        "--query", default="", help="Custom arXiv title/abstract query."
    )
    discover.add_argument(
        "--max-results", type=int, default=20, help="arXiv result limit, 1 through 50."
    )
    discover.add_argument(
        "--sort-by",
        choices=("submittedDate", "relevance", "lastUpdatedDate"),
        default="submittedDate",
    )
    discover.add_argument("--date", help="Hugging Face daily papers date, YYYY-MM-DD.")

    add = commands.add_parser(
        "add",
        help="Ingest a paper by arXiv ID, DOI, or local PDF path.",
        parents=[json_flag],
    )
    source = add.add_mutually_exclusive_group(required=True)
    source.add_argument("--arxiv", help="arXiv identifier or abs URL.")
    source.add_argument("--doi", help="DOI resolved through Crossref.")
    source.add_argument("--pdf", help="Local PDF path copied into the private vault.")
    add.add_argument(
        "--no-download",
        action="store_true",
        help="Skip the arXiv PDF download after metadata ingest.",
    )

    listing = commands.add_parser(
        "list", help="List papers in the vault.", parents=[json_flag]
    )
    listing.add_argument("--search", help="Keyword or full-text filter.")
    listing.add_argument("--year-min", type=int)
    listing.add_argument("--year-max", type=int)
    listing.add_argument(
        "--read-status", choices=("unread", "reading", "read", "archived")
    )
    listing.add_argument(
        "--starred", action=argparse.BooleanOptionalAction, default=None
    )
    listing.add_argument("--limit", type=int, default=50)
    listing.add_argument("--offset", type=int, default=0)

    show = commands.add_parser(
        "show", help="Show one paper, including notes and tags.", parents=[json_flag]
    )
    show.add_argument("paper_id", type=int)

    search = commands.add_parser(
        "search",
        help="Search titles, abstracts, PDF text, and notes.",
        parents=[json_flag],
    )
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=50)

    note = commands.add_parser(
        "note", help="Add a note to a vault paper.", parents=[json_flag]
    )
    note.add_argument("paper_id", type=int)
    note.add_argument("--content", required=True)
    note.add_argument("--highlight")
    note.add_argument("--page", type=int)

    update = commands.add_parser(
        "update",
        help="Set a paper's read status or star.",
        parents=[json_flag],
    )
    update.add_argument("paper_id", type=int)
    update.add_argument(
        "--read-status", choices=("unread", "reading", "read", "archived")
    )
    update.add_argument(
        "--starred", action=argparse.BooleanOptionalAction, default=None
    )

    collection = commands.add_parser("collection", help="Manage paper collections.")
    collection_commands = collection.add_subparsers(
        dest="collection_action", required=True
    )
    collection_commands.add_parser(
        "list", help="List collections.", parents=[json_flag]
    )
    created = collection_commands.add_parser(
        "create", help="Create a collection.", parents=[json_flag]
    )
    created.add_argument("name")
    created.add_argument("--description")
    shown = collection_commands.add_parser(
        "show", help="Show one collection.", parents=[json_flag]
    )
    shown.add_argument("collection_id", type=int)
    added = collection_commands.add_parser(
        "add", help="Add a paper to a collection.", parents=[json_flag]
    )
    added.add_argument("collection_id", type=int)
    added.add_argument("paper_id", type=int)

    explain = commands.add_parser(
        "explain",
        help="Write an explanation using DeepSeek or the abstract fallback.",
        parents=[json_flag],
    )
    explain.add_argument("paper_id", type=int)

    tag = commands.add_parser(
        "tag",
        help="Refresh topic tags using DeepSeek or keyword fallback.",
        parents=[json_flag],
    )
    tag.add_argument("paper_id", type=int)

    commands.add_parser(
        "topics", help="List named arXiv discovery topics.", parents=[json_flag]
    )
    commands.add_parser(
        "path", help="Print the resolved vault directory.", parents=[json_flag]
    )


def execute(args: argparse.Namespace) -> None:
    vault_path = _vault_path(args)
    if args.action == "topics":
        _emit(args, {"topics": list(TOPICS)}, "\n".join(TOPICS))
        return
    if args.action == "path":
        path = resolve_vault(vault_path, config=args.config)
        _emit(args, {"vault": str(path)}, str(path))
        return
    if args.action == "discover":
        vault = Vault.open(vault_path, config=args.config, create=False)
        imported = vault.imported_arxiv_ids()
        if args.source == "huggingface":
            papers = discover_huggingface(args.date)
        else:
            papers = discover_arxiv(
                topics=args.topic,
                query=args.query,
                max_results=args.max_results,
                sort_by=args.sort_by,
            )
        for paper in papers:
            paper["already_imported"] = paper.get("arxiv_id") in imported
        _emit(
            args,
            {"source": args.source, "papers": papers},
            "\n".join(
                f"{paper.get('arxiv_id') or '-':16}  {paper.get('title')}"
                for paper in papers
            )
            or "No papers found.",
        )
        return

    vault = Vault.open(
        vault_path,
        config=args.config,
        create=args.action not in {"list", "search", "show"},
    )
    if args.action == "add":
        if args.arxiv:
            paper = vault.add_arxiv(args.arxiv, download=not args.no_download)
        elif args.doi:
            paper = vault.add_doi(args.doi, download=not args.no_download)
        else:
            paper = vault.add_pdf(args.pdf)
        _emit(args, paper, f"{paper['id']}  {paper['title']}")
        return
    if args.action == "list":
        papers = vault.list_papers(
            search=args.search,
            year_min=args.year_min,
            year_max=args.year_max,
            read_status=args.read_status,
            starred=args.starred,
            limit=args.limit,
            offset=args.offset,
        )
        _emit(
            args,
            {"papers": papers, "vault": str(vault.root)},
            "\n".join(f"{paper['id']}  {paper['title']}" for paper in papers)
            or "No papers in the vault.",
        )
        return
    if args.action == "show":
        paper = vault.get(args.paper_id)
        _emit(args, paper, _show(paper))
        return
    if args.action == "search":
        papers = vault.search(args.query, limit=args.limit)
        _emit(
            args,
            {"query": args.query, "papers": papers},
            "\n".join(f"{paper['id']}  {paper['title']}" for paper in papers)
            or "No matching papers.",
        )
        return
    if args.action == "note":
        note = vault.add_note(
            args.paper_id, args.content, highlight=args.highlight, page=args.page
        )
        _emit(args, note, f"note {note['id']} on paper {args.paper_id}")
        return
    if args.action == "update":
        fields: dict[str, Any] = {}
        if args.read_status is not None:
            fields["read_status"] = args.read_status
        if args.starred is not None:
            fields["starred"] = args.starred
        if not fields:
            raise ValueError("Provide --read-status or --starred")
        paper = vault.update(args.paper_id, **fields)
        _emit(
            args,
            paper,
            f"{paper['id']}  {paper['read_status']}"
            + ("  starred" if paper["starred"] else ""),
        )
        return
    if args.action == "collection":
        if args.collection_action == "list":
            collections = vault.list_collections()
            _emit(
                args,
                {"collections": collections},
                "\n".join(
                    f"{item['id']}  {item['name']}  ({item['paper_count']})"
                    for item in collections
                )
                or "No collections.",
            )
            return
        if args.collection_action == "create":
            collection = vault.create_collection(args.name, args.description)
            _emit(args, collection, f"{collection['id']}  {collection['name']}")
            return
        if args.collection_action == "show":
            collection = vault.get_collection(args.collection_id)
            _emit(args, collection, f"{collection['id']}  {collection['name']}")
            return
        collection = vault.add_to_collection(args.collection_id, args.paper_id)
        _emit(args, collection, f"{collection['id']}  {collection['name']}")
        return
    if args.action == "explain":
        paper = vault.explain(args.paper_id)
        _emit(args, paper, paper.get("explanation") or "")
        return
    paper = vault.categorize(args.paper_id)
    _emit(
        args, paper, ", ".join(tag["name"] for tag in paper["tags"]) or paper["title"]
    )


def _vault_path(args: argparse.Namespace) -> str | None:
    if args.project and args.vault:
        raise ValueError("Use either --project or --vault")
    if args.project:
        from .project import load_project

        return str(load_project(args.project, config=args.config).vault)
    vault = args.vault
    return None if vault is None else str(vault)


def _emit(args: argparse.Namespace, payload: Any, text: str) -> None:
    if args.json:
        print(json.dumps(payload, default=str))
    else:
        print(text)


def _show(paper: dict[str, Any]) -> str:
    authors = ", ".join(paper.get("authors") or []) or "Unknown"
    tags = ", ".join(tag["name"] for tag in paper.get("tags") or [])
    lines = [
        paper["title"],
        f"id {paper['id']}",
        f"authors {authors}",
    ]
    if paper.get("arxiv_id"):
        lines.append(f"arxiv {paper['arxiv_id']}")
    if paper.get("doi"):
        lines.append(f"doi {paper['doi']}")
    if tags:
        lines.append(f"tags {tags}")
    if paper.get("explanation"):
        lines.append("")
        lines.append(str(paper["explanation"]))
    return "\n".join(lines)

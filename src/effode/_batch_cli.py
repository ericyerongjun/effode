"""Agent-facing commands. Review and launch are separate operations."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path


def configure(parser: argparse.ArgumentParser) -> None:
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("resources", help="Inspect local capacity without Docker.")
    commands.add_parser("schema", help="Read the installed batch JSON Schema offline.")
    plan = commands.add_parser(
        "plan", help="Resolve a batch JSON file for human review."
    )
    plan.add_argument("file", type=Path)
    plan.add_argument(
        "--project",
        help="Save the review under this named project's private runs directory.",
    )
    for action, help_text in (
        ("start", "Launch a reviewed batch in the background."),
        ("status", "Inspect progress, measurements and failures."),
        ("cancel", "Request cancellation and retain evidence."),
    ):
        command = commands.add_parser(action, help=help_text)
        command.add_argument("directory", type=Path)
        if action == "start":
            command.add_argument(
                "--approved",
                action="store_true",
                required=True,
                help="Confirm that the researcher authorized this exact plan.",
            )
    for command in commands.choices.values():
        command.add_argument(
            "--json", action="store_true", default=True, help="JSON is the default."
        )


def execute(args: argparse.Namespace) -> None:
    from . import _batch
    from .resources import discover
    from .storage import Storage

    result: object
    if args.action == "schema":
        result = _batch.schema()
    elif args.action == "resources":
        store = Storage.from_config()
        result = {"results": str(store.results), **asdict(discover(store.results))}
    elif args.action == "plan":
        results = None
        if args.project:
            from .project import load_project

            results = load_project(args.project).runs
        result = _batch.prepare_plan(args.file.expanduser().resolve(), results=results)
    else:
        directory = args.directory.expanduser().resolve()
        if args.action == "start":
            _batch.start(directory)
        elif args.action == "cancel":
            _batch.cancel(directory)
        result = _batch.status(directory)
    print(json.dumps(result, allow_nan=False))

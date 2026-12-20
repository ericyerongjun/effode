"""Command-line tools for research results, storage, and method declarations."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections.abc import Iterator, Sequence
from dataclasses import asdict
from importlib.metadata import version
from itertools import islice
from zipfile import BadZipFile

from . import _batch_cli, _catalog_cli, _papers_cli
from ._agent import agent_command
from .data import read_records
from .experiment import Task, _scorer, evaluate, predict, prepare
from .storage import Storage

_ROOTS = ("datasets", "cache", "results", "intermediates", "tmp")


def _display(value: object) -> str:
    """Keep terminal output on one line even for untrusted file metadata."""
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in str(value))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="effode",
        description="Prepare tasks, run methods, score predictions, and report results.",
    )
    parser.add_argument(
        "--version", action="version", version=f"effode {version('effode')}"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    _batch_cli.configure(
        commands.add_parser(
            "baseline", help="Plan and supervise isolated background trials (JSON)."
        )
    )
    mcp = commands.add_parser(
        "mcp", help="Connect an MCP client to a local research folder (mcp extra)."
    )
    mcp.add_argument("--workspace", required=True, help="Existing folder to share.")
    mcp.add_argument(
        "--zotero",
        action="store_true",
        help="Allow reading the local Zotero personal library.",
    )
    mcp.add_argument(
        "--protect-datasets",
        action="append",
        default=[],
        metavar="DIR",
        help="Keep this dataset tree read-only in addition to current storage settings.",
    )
    setup = mcp.add_mutually_exclusive_group()
    setup.add_argument(
        "--print-config",
        choices=("codex", "json"),
        help="Print client configuration and exit without starting the server.",
    )
    setup.add_argument(
        "--install-codex",
        metavar="PROJECT",
        help="Register effode in this project's .codex/config.toml and exit.",
    )
    _catalog_cli.configure(
        commands.add_parser(
            "catalog",
            help="Choose datasets or baseline code and retrieve selected files.",
        )
    )
    _papers_cli.configure(
        commands.add_parser(
            "papers",
            help="Discover papers and keep a private vault (JSON available).",
        )
    )
    project = commands.add_parser(
        "project",
        help="Create or inspect a named research project and its private vault.",
    )
    project_commands = project.add_subparsers(dest="action", required=True)
    created = project_commands.add_parser(
        "init", help="Create a project record and vault outside the research tree."
    )
    created.add_argument("name", help="Lowercase project name.")
    created.add_argument(
        "--root",
        default=".",
        help="Existing research project directory. The command does not edit it.",
    )
    created.add_argument("--config", help="Read this storage profile.")
    shown = project_commands.add_parser("show", help="Show one project record.")
    shown.add_argument("name")
    shown.add_argument("--config", help="Read this storage profile.")
    listed = project_commands.add_parser("list", help="List project records.")
    listed.add_argument("--config", help="Read this storage profile.")
    for command in (created, shown, listed):
        command.add_argument(
            "--json", action="store_true", help="Print machine-readable output."
        )
    ui = commands.add_parser(
        "ui",
        help="Serve the localhost research interface for one project.",
    )
    ui.add_argument("--project", required=True, help="Named project to open.")
    ui.add_argument("--port", type=int, default=8765, help="Loopback port.")
    ui.add_argument("--config", help="Read this storage profile.")
    agent = commands.add_parser(
        "agent",
        help="Read the research skill, open one offline guide or install the skill.",
    )
    guidance = agent.add_mutually_exclusive_group()
    guidance.add_argument(
        "--guide",
        metavar="TOPIC",
        help="Read one guide for this version. Start with index or use a topic such as experiments.",
    )
    guidance.add_argument(
        "--install",
        choices=("codex", "claude"),
        help="Install project-local guidance for this agent.",
    )
    agent.add_argument(
        "--project",
        default=".",
        help="Existing research project directory for installation.",
    )
    agent.add_argument(
        "--json", action="store_true", help="Print machine-readable output."
    )
    brainstorm = commands.add_parser(
        "brainstorm",
        help="Discuss a method, experiment, or paper question without editing files.",
    )
    brainstorm.add_argument("question", help="Research question in ordinary language.")
    brainstorm.add_argument(
        "--mode",
        choices=("auto", "mat", "opt"),
        default="auto",
        help="Mat explains and computes. Opt marks workspace work. Default: auto.",
    )
    brainstorm.add_argument(
        "--previous",
        choices=("mat", "opt"),
        help="Keep this mode when the current request is ambiguous.",
    )
    brainstorm.add_argument(
        "--notes",
        help="Private notes in the research project. Read only; never written here.",
    )
    brainstorm.add_argument(
        "--offline",
        action="store_true",
        help="Skip the optional model even when DEEPSEEK_API_KEY is set.",
    )
    verify = commands.add_parser(
        "verify",
        help="Check a small claim locally, with optional model review.",
    )
    verify.add_argument("--left", help="First expression or answer.")
    verify.add_argument("--right", help="Second expression or answer.")
    verify.add_argument("--claim", help="Claim to check. May contain A = B or A vs B.")
    verify.add_argument(
        "--evidence", help="Short evidence note for an optional model review."
    )
    verify.add_argument(
        "--model",
        action="store_true",
        help="Ask DeepSeek to review the claim when DEEPSEEK_API_KEY is set.",
    )
    selection = commands.add_parser(
        "prepare", help="Select task fields from JSON, JSONL, CSV, or ZIP."
    )
    selection.add_argument("file")
    selection.add_argument("--member", help="Exact path inside a ZIP archive.")
    selection.add_argument("--id-field", default="id")
    selection.add_argument("--input-field", default="input")
    selection.add_argument("--reference-field", default="reference")
    selection.add_argument("--source", help="Dataset revision or selection note.")
    selection.add_argument(
        "--output",
        help="New directory. Defaults to a fresh directory under the results root.",
    )
    selection.add_argument(
        "--project",
        help="Save the prepared selection under this named project's runs directory.",
    )
    da = commands.add_parser(
        "dabench",
        help="Prepare selected InfiAgent-DABench development tasks from local files.",
    )
    da.add_argument(
        "root", help="Directory containing dev questions, labels and tables."
    )
    da.add_argument("--level")
    da.add_argument("--concept")
    da.add_argument("--table", help="Exact CSV filename.")
    da.add_argument("--limit", type=int, help="Take the first N matching tasks.")
    da.add_argument("--source", help="Revision of the local dataset.")
    da.add_argument(
        "--output", help="New task directory. Defaults to the results root."
    )
    da.add_argument(
        "--project",
        help="Save the prepared selection under this named project's runs directory.",
    )
    inference = commands.add_parser(
        "predict", help="Run a trusted command on the prepared inputs."
    )
    inference.add_argument(
        "--output", help="New predictions JSONL path. Place options before DIRECTORY."
    )
    inference.add_argument("directory", metavar="DIRECTORY")
    inference.add_argument(
        "method",
        nargs=argparse.REMAINDER,
        help="Executable and arguments. Reads JSONL on stdin and writes predictions on stdout.",
    )
    scoring = commands.add_parser(
        "evaluate", help="Score predictions and print report-ready CSV."
    )
    scoring.add_argument("directory")
    scoring.add_argument(
        "--metric",
        choices=("exact_match", "dabench", "databench"),
        default="exact_match",
        help="Literal text match (default), InfiAgent-DABench agreement, or SemEval DataBench accuracy.",
    )
    scoring.add_argument(
        "--label", required=True, help="Name of the method or condition."
    )
    scoring.add_argument(
        "--predictions",
        help="Saved predictions. Defaults to predictions.jsonl in the task directory.",
    )
    scoring.add_argument(
        "--scores", help="Save individual outcomes to a new JSONL file."
    )
    report = commands.add_parser(
        "report", help="Export a table or comparison figure from measured results."
    )
    report.add_argument(
        "csv", help="UTF-8 CSV with label,value and optional lower,upper."
    )
    report.add_argument(
        "--metric", required=True, help="Name of the measured quantity."
    )
    report.add_argument("--output", required=True, help="New report directory.")
    report.add_argument("--unit", help="Unit shared by the measurements.")
    report.add_argument(
        "--interval", help="Meaning of the supplied lower and upper bounds."
    )
    report.add_argument("--source", help="Optional run identifier or provenance note.")
    report.add_argument(
        "--format",
        choices=("tex", "pdf", "svg", "png"),
        action="append",
        help="Repeat to select multiple outputs. Defaults to tex. Figures need effode[figures].",
    )
    paths = commands.add_parser(
        "paths", help="Resolve storage settings without writing files."
    )
    paths.add_argument("--config", help="Read this TOML profile.")
    paths.add_argument("--home", help="Override the common storage root.")
    for name in _ROOTS:
        paths.add_argument(f"--{name}", help=f"Override the {name} directory.")
    paths.add_argument(
        "--datasets-read-only",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Override the requested dataset access policy.",
    )
    recipe = commands.add_parser("recipe", help="Inspect a baseline recipe.")
    validate = recipe.add_subparsers(required=True).add_parser(
        "validate", help="Validate a recipe without running its entry point."
    )
    validate.add_argument("path", help="UTF-8 recipe JSON file.")
    for command in (
        paths,
        validate,
        report,
        selection,
        da,
        inference,
        scoring,
        brainstorm,
        verify,
    ):
        command.add_argument(
            "--json", action="store_true", help="Print machine-readable output."
        )
    return parser


def _tasks(args: argparse.Namespace) -> Iterator[Task]:
    for index, row in enumerate(read_records(args.file, member=args.member), 1):
        try:
            yield Task(
                row[args.id_field], row[args.input_field], row[args.reference_field]
            )
        except KeyError as exc:
            raise ValueError(f"Record {index} has no field {exc}") from exc


def _evaluate(args: argparse.Namespace) -> None:
    result = evaluate(
        args.directory,
        _scorer(args.metric),
        label=args.label,
        predictions=args.predictions,
        scores=args.scores,
    )
    if args.json:
        print(
            json.dumps(
                {"label": result.label, "value": result.value, "metric": args.metric}
            )
        )
    else:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("label", "value"))
        writer.writerow((result.label, result.value))


def _paths(args: argparse.Namespace) -> None:
    storage = Storage.from_config(
        args.config,
        home=args.home,
        datasets=args.datasets,
        cache=args.cache,
        results=args.results,
        intermediates=args.intermediates,
        tmp=args.tmp,
        datasets_read_only=args.datasets_read_only,
    )
    settings = {name: str(getattr(storage, name)) for name in _ROOTS}
    values: dict[str, str | bool] = {
        **settings,
        "datasets_read_only": storage.datasets_read_only,
    }
    sources = dict(storage.sources)
    if args.json:
        print(json.dumps({"settings": values, "sources": sources}, sort_keys=True))
    else:
        for name, value in values.items():
            print(f"{name:20} {_display(value)}  [{_display(sources[name])}]")


def _project_storage(args: argparse.Namespace) -> Storage | None:
    if args.output or not args.project:
        return None
    from dataclasses import replace

    from .project import load_project

    return replace(Storage.from_config(), results=load_project(args.project).runs)


def _project(args: argparse.Namespace) -> None:
    from .project import init_project, list_projects, load_project

    if args.action == "list":
        rows = [project.as_dict() for project in list_projects(config=args.config)]
        if args.json:
            print(json.dumps({"projects": rows}))
        else:
            print(
                "\n".join(f"{row['name']}  {row['vault']}" for row in rows)
                or "No projects."
            )
        return
    if args.action == "init":
        record = init_project(args.name, args.root, config=args.config).as_dict()
    else:
        record = load_project(args.name, config=args.config).as_dict()
    print(json.dumps(record) if args.json else record["vault"])


def _brainstorm(args: argparse.Namespace) -> None:
    from .brainstorm import brainstorm

    result = brainstorm(
        args.question,
        mode=args.mode,
        notes=args.notes,
        previous=args.previous,
        offline=args.offline,
    )
    if args.json:
        print(json.dumps(result, sort_keys=True))
        return
    mode = result["mode"]
    print(f"mode               {mode['mode']} ({mode['source']}: {mode['reason']})")
    print(result["guidance"])
    print(result["discussion"])
    for heading in ("hypotheses", "controls", "missing_choices", "next_steps"):
        print(f"{heading}:")
        for item in result[heading]:
            print(f"  - {item}")
    model = result["model"]
    detail = model["detail"]
    shown = detail if isinstance(detail, str) else json.dumps(detail, sort_keys=True)
    print(f"model              {model['status']}: {_display(shown)}")


def _verify(args: argparse.Namespace) -> None:
    from .verify import verify_idea

    result = verify_idea(
        left=args.left,
        right=args.right,
        claim=args.claim,
        evidence=args.evidence,
        model=args.model,
    )
    if args.json:
        print(json.dumps(result, sort_keys=True))
        return
    local = result["local"]
    verdict = (
        "equivalent"
        if local["equivalent"] is True
        else "not equivalent"
        if local["equivalent"] is False
        else "undetermined"
    )
    print(f"local              {verdict} ({local['method']}): {local['detail']}")
    model = result["model"]
    print(f"model              {model['status']}: {_display(model['detail'])}")


def _recipe(args: argparse.Namespace) -> None:
    from .recipes import inspect_recipe

    info = inspect_recipe(args.path)
    if args.json:
        print(json.dumps(asdict(info), sort_keys=True))
    else:
        print(
            f"Valid declaration    {info.id} ({_display(info.version)}, {info.origin})"
        )


def _report(args: argparse.Namespace) -> None:
    from .reporting import export_report

    manifest = export_report(
        args.csv,
        metric=args.metric,
        output=args.output,
        unit=args.unit,
        interval=args.interval,
        source=args.source,
        formats=args.format or ("tex",),
    )
    print(json.dumps({"manifest": str(manifest)}) if args.json else _display(manifest))


def main(argv: Sequence[str] | None = None) -> int:
    """Return 0 on success or 1 for invalid input. argparse uses 2 for usage errors."""
    args = _parser().parse_args(argv)
    try:
        if args.command == "baseline":
            try:
                _batch_cli.execute(args)
            except RuntimeError as exc:
                raise ValueError(str(exc)) from exc
        elif args.command == "mcp":
            from ._mcp import serve

            serve(
                args.workspace,
                zotero=args.zotero,
                config=args.print_config,
                project=args.install_codex,
                protected=args.protect_datasets,
            )
        elif args.command == "catalog":
            _catalog_cli.execute(args)
        elif args.command == "papers":
            _papers_cli.execute(args)
        elif args.command == "project":
            _project(args)
        elif args.command == "ui":
            from ._ui import serve as serve_ui
            from .project import load_project

            serve_ui(
                load_project(args.project, config=args.config),
                port=args.port,
                config=args.config,
            )
        elif args.command == "agent":
            agent_command(args)
        elif args.command == "brainstorm":
            _brainstorm(args)
        elif args.command == "verify":
            _verify(args)
        elif args.command in {"prepare", "dabench"}:
            if args.command == "dabench":
                from .data_agent.dabench import tasks

                selected = tasks(
                    args.root, level=args.level, concept=args.concept, table=args.table
                )
                source = (
                    f"{args.source or 'Local InfiAgent-DABench dev'}, level={args.level!r}, "
                    f"concept={args.concept!r}, table={args.table!r}, limit={args.limit!r}"
                )
                directory = prepare(
                    islice(selected, args.limit),
                    output=args.output,
                    source=source,
                    storage=_project_storage(args),
                )
            else:
                directory = prepare(
                    _tasks(args),
                    output=args.output,
                    source=args.source,
                    storage=_project_storage(args),
                )
            print(
                json.dumps({"directory": str(directory)})
                if args.json
                else _display(directory)
            )
        elif args.command == "predict":
            path = predict(args.directory, args.method, output=args.output)
            print(
                json.dumps({"predictions": str(path)}) if args.json else _display(path)
            )
        elif args.command == "evaluate":
            _evaluate(args)
        elif args.command == "paths":
            _paths(args)
        elif args.command == "report":
            _report(args)
        else:
            _recipe(args)
    except (ValueError, OSError, BadZipFile) as exc:
        message = str(exc)
        print(
            json.dumps({"error": message})
            if getattr(args, "json", False)
            else f"effode: {_display(message)}",
            file=sys.stderr,
        )
        return 1
    return 0

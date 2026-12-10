"""Give coding agents the skill and task guides for the installed version."""

import argparse
import json
from importlib.metadata import version
from importlib.resources import files
from importlib.resources.abc import Traversable
from pathlib import Path

_NAME = "effode-research"
_SKILL = files("effode").joinpath("skills", _NAME)


def _guides() -> dict[str, Traversable]:
    directory = files("effode").joinpath("guides")
    # Editable installs import src/effode directly. Use the same docs tree
    # that Hatch includes under effode/guides in the wheel.
    if not directory.is_dir():
        source = Path(__file__).resolve().parent
        if source.parent.name != "src" or not (source.parent.parent / "docs").is_dir():
            raise ValueError("Missing packaged guides. Reinstall effode.")
        directory = source.parent.parent / "docs"
    return {
        file.name.removesuffix(".md"): file
        for file in directory.iterdir()
        if file.name.endswith(".md") and file.is_file()
    }


def _install(project: Path, agent: str) -> dict[str, object]:
    if not project.is_dir() or project.samefile(Path.home()):
        raise ValueError("Choose an existing project directory other than your home")
    folder = {"codex": ".agents", "claude": ".claude"}[agent]
    directory = project / folder / "skills" / _NAME
    names = ["SKILL.md"]
    if agent == "codex":
        names.append("agents/openai.yaml")

    # Check all local edits before adding any missing files.
    pending = {}
    for name in names:
        path = directory / name
        if path.resolve() != path:
            raise ValueError(f"Choose a project skill path without symlinks: {path}")
        content = _SKILL.joinpath(*name.split("/")).read_bytes()
        if not path.exists():
            pending[path] = content
        elif not path.is_file() or path.read_bytes() != content:
            raise ValueError(
                f"Keeping local file {path}. Compare with 'effode agent' and preserve project edits."
            )

    for path, content in pending.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(content)
    return {
        "skill": _NAME,
        "agent": agent,
        "directory": str(directory),
        "files": names,
        "status": "installed" if pending else "unchanged",
    }


def agent_command(args: argparse.Namespace) -> None:
    """Print instructions by default. Only explicit installation writes files."""
    if args.install is None:
        guides = _guides()
        if args.guide is None:
            source = _SKILL.joinpath("SKILL.md")
        elif args.guide in guides:
            source = guides[args.guide]
        else:
            raise ValueError(
                f"Unknown guide {args.guide!r}. Choose from {', '.join(sorted(guides))}"
            )
        instructions = source.read_text(encoding="utf-8")
        if args.json:
            details = (
                {"guides": sorted(guides)}
                if args.guide is None
                else {"guide": args.guide}
            )
            print(
                json.dumps(
                    {
                        "skill": _NAME,
                        "version": version("effode"),
                        "instructions": instructions,
                        **details,
                    }
                )
            )
        else:
            print(instructions, end="")
        return
    result = _install(Path(args.project).expanduser().resolve(), args.install)
    print(
        json.dumps(result)
        if args.json
        else f"{result['status']}  {result['directory']}"
    )

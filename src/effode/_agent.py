"""Display the packaged research skill or install it in one project."""

import argparse
import json
from importlib.resources import files
from pathlib import Path

_NAME = "effode-research"
_SKILL = files("effode").joinpath("skills", _NAME)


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
                f"Keeping local file {path}. Compare it with the bundled skill."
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
        instructions = _SKILL.joinpath("SKILL.md").read_text(encoding="utf-8")
        if args.json:
            print(json.dumps({"skill": _NAME, "instructions": instructions}))
        else:
            print(instructions, end="")
        return
    result = _install(Path(args.project).expanduser().resolve(), args.install)
    print(
        json.dumps(result)
        if args.json
        else f"{result['status']}  {result['directory']}"
    )

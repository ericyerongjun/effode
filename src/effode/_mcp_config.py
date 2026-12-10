"""Generate local client settings and register a server in one Codex project."""

import json
import os
import sys
import tomllib
from pathlib import Path

from .storage import _check_outside_datasets

# Codex passes a limited environment to local servers. These settings locate
# the current storage policy. The arguments also preserve already protected roots.
_STORAGE_ENV = [
    "EFFODE_CONFIG",
    "EFFODE_HOME",
    "EFFODE_DATASETS_DIR",
    "EFFODE_DATASETS_READ_ONLY",
    "XDG_CONFIG_HOME",
]


def configuration(
    root: Path, zotero: bool, protected: tuple[Path, ...], style: str
) -> str:
    args = ["-I", "-m", "effode", "mcp", "--workspace", str(root)]
    for path in protected:
        args.extend(["--protect-datasets", str(path)])
    if zotero:
        args.append("--zotero")
    if style == "codex":
        return "\n".join(
            [
                "[mcp_servers.effode]",
                "command = " + json.dumps(sys.executable, ensure_ascii=False),
                "args = " + json.dumps(args, ensure_ascii=False),
                "env_vars = " + json.dumps(_STORAGE_ENV),
            ]
        )
    return json.dumps(
        {"mcpServers": {"effode": {"command": sys.executable, "args": args}}}, indent=2
    )


def install_codex(project: str, table: str, protected: tuple[Path, ...]) -> str:
    """Append a missing table. Leave existing settings, comments and permissions intact."""
    root = Path(project).expanduser().resolve(strict=True)
    folder = root / ".codex"
    path = folder / "config.toml"
    home = Path(os.environ.get("CODEX_HOME", "~/.codex")).expanduser().resolve()
    global_folder = folder == home or (
        folder.exists() and home.exists() and folder.samefile(home)
    )
    if not root.is_dir() or root.samefile(Path.home()) or global_folder:
        raise ValueError(
            "Choose a research project outside the global Codex configuration"
        )
    if path.resolve() != path:
        raise ValueError("Choose a project configuration without symbolic links")
    for datasets in protected:
        _check_outside_datasets(path, datasets)

    exists = path.exists()
    if exists and (not path.is_file() or path.stat().st_nlink > 1):
        raise ValueError("Choose a regular project configuration without hard links")
    original = path.read_bytes() if exists else b""
    servers = tomllib.loads(original.decode("utf-8")).get("mcp_servers", {})
    if not isinstance(servers, dict):
        raise ValueError(f"Expected an mcp_servers table in {path}")
    if "effode" in servers:
        current = servers["effode"]
        wanted = tomllib.loads(table)["mcp_servers"]["effode"]
        if isinstance(current, dict) and all(
            current.get(k) == v for k, v in wanted.items()
        ):
            return (
                f"Already registered in {path}. Existing tool settings are unchanged."
            )
        raise ValueError(
            f"Keeping existing effode settings in {path}. Compare with --print-config codex."
        )

    addition = (b"\n\n" if original else b"") + table.encode("utf-8") + b"\n"
    # An inline parent table, for instance, cannot be extended in TOML.
    tomllib.loads((original + addition).decode("utf-8"))
    folder.mkdir(exist_ok=True)
    with path.open("ab" if exists else "xb", buffering=0) as stream:
        if stream.tell() != len(original):
            raise ValueError("Configuration changed during setup. Review it and retry.")
        try:
            if stream.write(addition) != len(addition):
                raise OSError("Could not write the complete Codex configuration")
        except OSError:
            stream.truncate(len(original))
            raise
    return f"Registered effode in {path}. Open a new Codex session in the trusted project and check /mcp."

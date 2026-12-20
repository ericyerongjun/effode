# Storage configuration

Run `effode paths` to inspect the effective locations and the source of each setting. Python callers use `effode.Storage.from_config(config=None, **overrides)`. The returned immutable object exposes absolute paths, the requested dataset access policy, and a read-only `sources` mapping.

Resolution reads the selected configuration without creating directories, probing write permissions, downloading files, or changing process settings. It does not relocate files or redirect third-party caches. Consumers must honor the returned policy when opening datasets.

The [paper vault](papers.md) defaults to `$EFFODE_HOME/papers` when `EFFODE_HOME` is set, otherwise `results/papers`. Override it with `--vault`, `--project`, or `EFFODE_PAPERS_DIR`. A named [project](ui.md) keeps its vault under `$EFFODE_HOME/projects/NAME/papers`, or `results/projects/NAME/papers`. [`prepare` and `run`](experiments.md) use the results root by default. They reject preparation inside a configured read-only dataset tree. [Hub streaming](data.md#hugging-face-hub) passes a directory under the cache root to Datasets. Choose explicit output paths and third-party caches outside protected mounts. Use filesystem permissions to enforce access across tools.

## First setup with Codex or Claude Code

Include this choice in the [planning interview](workflow.md). Confirm the resulting paths in the plan before using them for experiments.

1. Check the researcher's instructions, existing project settings and any private storage decision for this machine. Run `effode paths --json` in the actual execution environment. Show the five resolved directories and whether datasets are read-only. On a remote server, use the server's paths.
2. If the choice is still open, ask once. **Would you like to keep these locations, put everything under one parent folder, or change specific directories?** Invite partial overrides and any read-only dataset requirement in the same message. Let the researcher reply with just “keep”, one path or the settings they want to change. Do not ask separately about each directory. If they defer, continue work that needs no storage decision.
3. For one parent, set `EFFODE_HOME`. Its five subdirectories are named `datasets`, `cache`, `results`, `intermediates` and `tmp`. For individual choices, use the variables below. Preserve unspecified settings and existing read-only protections. Check for higher-priority overrides and shared mounts before redirecting anything. A new destination never implies permission to move or delete existing files.
4. Verify with `effode paths --json` under the proposed run settings. Check the resolved paths, their sources and the read-only flag. Report the final mapping. Before a large transfer or run, check that the intended mounts are present and have suitable permissions and space. Resolve conflicts with the researcher before using another location.

### Reuse the decision across sessions

Use an existing private project configuration when available. Otherwise record the decision in `.effode/storage.local.md` at the research project root, shared by both agents. In Git projects, ensure the file is untracked and locally excluded **before** writing paths. If needed, add `/.effode/storage.local.md` to the local exclude file located by `git rev-parse --git-path info/exclude` and verify with `git check-ignore`. Preserve other entries. If private persistence is unavailable or declined, keep the choice in the session and explain that limitation.

Record which machine the choice applies to, the accepted locations and only the settings needed to reproduce them. For “keep”, record acceptance of the existing setup. For an existing profile, record its absolute path. Preserve other machines' decisions. Omit credentials. Keep global configuration and shell startup files unchanged unless requested.

The note is for agents. Effode does not automatically load it. Read it as data and apply the agreed environment to every relevant shell, Python process and scheduled job. Use `EFFODE_CONFIG` for a selected profile. Selecting a new profile replaces the previous profile, so prefer per-directory overrides for partial changes. Verify the result again in a new session. Ask again only about missing or changed choices, conflicts or unavailable storage.

Use explicit destinations under the chosen roots for operations that require them, including `effode report --output`. Configure independent caches such as [Hugging Face](data.md#hugging-face-hub) where relevant. Sharing a folder or Zotero library with an [MCP client](mcp.md) is a separate decision.

## Settings

| Purpose | TOML key under `[paths]` | Environment variable |
| --- | --- | --- |
| Common parent for all five directories | `home` | `EFFODE_HOME` |
| Original datasets and immutable snapshots | `datasets` | `EFFODE_DATASETS_DIR` |
| Rebuildable downloads and indexes | `cache` | `EFFODE_CACHE_DIR` |
| Durable results and evidence | `results` | `EFFODE_RESULTS_DIR` |
| Working files and intermediate transformations | `intermediates` | `EFFODE_INTERMEDIATES_DIR` |
| Short-lived worker files | `tmp` | `EFFODE_TMP_DIR` |

Under `[storage]`, set the Boolean `datasets_read_only` to request read-only dataset access. The environment equivalent is `EFFODE_DATASETS_READ_ONLY`, which accepts true, false, 1, or 0. The default is false. Filesystem permissions still apply.

Each path can be overridden with the corresponding Python keyword or CLI flag. The read-only flags are `--datasets-read-only` and `--no-datasets-read-only`.

## Resolution order

1. Explicit Python arguments or CLI flags.
2. Environment variables.
3. One selected TOML profile.
4. Platform defaults.

Within a level, the specific directory wins over the common parent. A higher-priority common parent overrides lower-priority individual paths. The common parent supplies a subdirectory named for each setting.

Select a profile with `--config`, the Python `config` argument, or `EFFODE_CONFIG`. Otherwise effode checks the user configuration directory for `effode/config.toml`. An explicitly selected missing profile is an error. Unknown settings are rejected. Relative profile paths resolve against the profile directory. Other relative paths use the working directory. Paths support `~` and `${NAME}` expansion. Referenced environment variables must be set and nonempty.

On Linux, defaults follow the XDG configuration, data, and cache directories. Absolute XDG overrides also take precedence over native macOS and Windows locations. Temporary paths use the first available temporary environment setting or the platform fallback. Applications sharing a root should create private per-run workspaces and publish durable evidence before releasing scratch.

The JSON CLI response contains `settings` and `sources`. Inspect it for private machine paths before sharing. Input and filesystem errors return status 1. Invalid command syntax returns status 2.

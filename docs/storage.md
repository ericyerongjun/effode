# Storage configuration

Run `effode paths` to inspect the effective locations and the source of each setting. Python callers use `effode.Storage.from_config(config=None, **overrides)`. The returned immutable object exposes absolute paths, the requested dataset access policy, and a read-only `sources` mapping.

Resolution reads the selected configuration without creating directories, probing write permissions, downloading files, or changing process settings. It does not relocate files or redirect third-party caches. Consumers must honor the returned policy when opening datasets.

[`prepare` and `run`](experiments.md) use the results root by default. They reject preparation inside a configured read-only dataset tree. [Hub streaming](data.md#hugging-face-hub) passes a directory under the cache root to Datasets. Choose explicit output paths and third-party caches outside protected mounts. Use filesystem permissions to enforce access across tools.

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

# Read and select data

The readers in `effode.data` return single-pass Python iterators. Each row is a dictionary in the source's schema. Reading begins on iteration. Call the reader again for another pass, or save your selected tasks with `effode.prepare` for reuse.

## Local files and ZIP archives

Use `read_records(path, *, member=None)` with a UTF-8 file. Relative paths use the working directory. To read from a configured dataset root, pass a path under `Storage.from_config().datasets`. Local reads need only the base installation and never write to the source.

| File | Interpretation | Memory |
| --- | --- | --- |
| `.jsonl`, `.ndjson` | One JSON object per nonblank line. Nested fields retain their structure. | One record at a time |
| `.csv` | Comma-separated text with unique, nonempty headers and a consistent column count. Values remain strings, including IDs with leading zeros. | One record at a time |
| `.json` | One array of JSON objects, as in the original [ToolACE](toolace.md) release. | The full array |
| `.zip` | Supply the exact `member` path, including any directories. It must occur once. Its extension selects one of the readers above. | As above, plus the archive directory. No extraction. |

## Hugging Face Hub

Install the optional dependency in the same environment as effode.

```sh
python -m pip install "effode[huggingface] @ git+https://github.com/ericyerongjun/effode.git@data-agent"
```

Use `read_huggingface(repo_id, *, split, revision, config=None, storage=None)`. Supply the Hub repository ID, a named split, and a revision. Prefer a commit for repeatable selections. Use `config` for datasets with multiple configurations. Private or gated data requires the appropriate access and Hugging Face authentication.

The reader calls [Datasets in streaming mode](https://huggingface.co/docs/datasets/en/stream). Network access and transfer size depend on the source. Some formats can require downloading a whole file even for one row. Convert decoded media or other non-JSON fields before preparing tasks.

Effode passes `storage.cache / "huggingface" / "datasets"` as the Datasets cache directory, resolving [storage](storage.md) from configuration by default. The [Hub cache](https://huggingface.co/docs/datasets/en/cache) has separate settings. Set `HF_HOME` or `HF_HUB_CACHE` before starting Python to control its location. Keep writable caches outside read-only dataset mounts. Effode leaves process settings unchanged.

## Select a task subset

1. Preserve source IDs. If a release has none, assign positions in the original order before filtering.
2. Use a generator expression or `filter` for task-specific conditions. Apply `itertools.islice` afterward to cap the number of matches. This selects a prefix and can introduce order bias. Close a retained reader when stopping early.
3. Map each selected record to `effode.Task(id, input, reference)`. Expose only the intended input to the method. Keep held-out answers and later conversation turns in the reference or omit them.
4. Pass the tasks to `effode.prepare`. In `source`, record the revision, split or archive member, filters, and sampling rule. Reuse that directory when comparing methods on the same population.

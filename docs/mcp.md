# Connect papers, measurements and slides

Effode provides a local [Model Context Protocol server](https://modelcontextprotocol.io/docs/develop/connect-local-servers). Your client starts it over standard input and output. You can use it from a writing project without cloning effode, opening a network port, or running a separate service.

The client supplies the model and decides which tools to call. Effode reads sources, runs its reporting code and writes files. Review the model’s interpretation, numbers and citations.

## 1. Choose what to share

Use a dedicated folder containing only material the client may see. The server can list supported files, read their contents and write new drafts in that folder. A hosted client may send tool results to its provider. Follow your institution’s rules for unpublished papers and private measurements.

In an activated [Python environment](../README.md#install), install the tools and create a folder. Replace the folder with an existing research directory if preferred.

```sh
python -m pip install "effode[mcp,figures] @ git+https://github.com/ericyerongjun/effode.git"
mkdir -p "$HOME/effode-papers"
```

Omit `,figures` if you already have plots or only need tables. On Windows, create the folder in Explorer or PowerShell. The configuration generator works on Windows, macOS and Linux.

## 2. Connect one client

Run the command for your client in the environment you just installed. **Add `--zotero` only if you want access to your personal library** and have completed the [Zotero setup](#zotero-desktop). Keep machine-specific paths and settings private.

### Codex

From the root of your research project, register the server for that project. Skip this step if you already ran it from the README.

```sh
effode mcp --workspace "$HOME/effode-papers" --install-codex .
```

This appends the missing `[mcp_servers.effode]` table to `.codex/config.toml`. It preserves unrelated settings and stops if an existing effode registration differs. It leaves trust decisions, approval policies and global settings alone. Codex loads project configuration in trusted projects. Open a fresh session there and check `/mcp` in the CLI. The optional [research skill](../README.md#use-a-coding-agent) can be invoked with `$effode-research`.

**Upgrading or reviewing first?** Run `effode mcp --workspace "$HOME/effode-papers" --print-config codex`. Include `--zotero` if appropriate. Compare the printed settings with your existing table and merge the command, arguments and environment names. Keep local tool filters and approval settings. Earlier configurations may omit storage protections. Restart the session after changes.

**Choose which tools Codex sees.** Set `enabled_tools` inside the server table to a list of the tool names below. For catalog access alone, use `enabled_tools = ["search_catalog", "describe_resource"]`. Entries in `disabled_tools` take precedence. These filters apply to this MCP server. Other client capabilities, including shell access, have their own permissions.

The [Codex MCP guide](https://developers.openai.com/codex/mcp/) covers client settings. The official [CLI implementation](https://github.com/openai/codex/blob/main/codex-rs/cli/src/mcp_cmd.rs) registers `codex mcp add` globally. Effode uses the project file so different projects can share different folders.

### Claude Code

Run this from your research project on macOS or Linux. The local scope keeps registration private to you in that project.

```sh
claude mcp add --scope local --transport stdio effode -- "$(python -c 'import sys; print(sys.executable)')" -I -m effode mcp --workspace "$HOME/effode-papers"
```

Use `/mcp` to check the connection. For PowerShell, assign `$python = python -c "import sys; print(sys.executable)"` and use `$python` in place of the quoted command substitution. See [Claude Code MCP setup](https://code.claude.com/docs/en/mcp).

### Claude Desktop and other local clients

```sh
effode mcp --workspace "$HOME/effode-papers" --print-config json
```

In Claude Desktop, open Settings → Developer → Edit Config. Merge the printed `effode` entry under `mcpServers` and fully restart the app. In other clients that support local stdio, use the printed command and arguments. A remote service that accepts only an HTTP URL cannot launch this server directly.

## 3. Verify the connection

Ask the client to call `list_files` without arguments, then `search_catalog` with topic `data-agent`. An empty folder is fine. You should see the local catalog without downloading a dataset. If the server is missing, check the client’s MCP status and regenerate the configuration after moving the environment or folder. Running `effode mcp --workspace DIR` directly waits for protocol messages.

If you restricted the tool list, choose an enabled tool for this check. Both `read_pdf` and `read_text` accept a zero-based character offset and a `limit` of 1 to 16,000 characters per call. If a client truncates a result, retry the same offset with a smaller limit before following `next_offset`.

## Zotero Desktop

1. Run Zotero on the **same machine** as the server. In Settings → Advanced, enable “Allow other applications on this computer to communicate with Zotero”. This enables Zotero’s [local API](https://www.zotero.org/support/dev/web_api/v3/local_api) for local applications. Keep Zotero open.
2. Add `--zotero` to the server arguments, or regenerate the configuration with that flag. Restart the connection. The three extra tools can read across your personal library, beyond the shared folder. Effode uses read-only requests to loopback port 23119. It needs no key. Keep the port local.
3. Ask the client to search by title or author, let you select the record, then read its metadata and the chosen attachment. Check the DOI, author order and publication details before citing.

| Tool | What the client receives |
| --- | --- |
| `zotero_search` | Matching records and item keys. Use `next_start` for another page. |
| `zotero_paper` | Available citation fields, abstract and attachment keys for one item. |
| `zotero_text` | [Indexed attachment text](https://www.zotero.org/support/dev/web_api/v3/fulltext_content) in chunks. Use the attachment key and follow `next_offset`. Check reported index coverage. |

A Zotero item key identifies a record. Use the manuscript’s actual citation key for BibTeX. The client can draft a bibliography from verified metadata. Effode does not modify the library or create live Zotero citation fields. Group libraries are outside this integration. If indexing is incomplete, place an authorized PDF copy in the shared folder. For a remote Linux compute server, keep the writing tools on the Zotero machine and transfer only the measurements and sources you intend to use.

## From source to editable output

| Task | Tools and limits |
| --- | --- |
| Find research components | `search_catalog` filters the installed index. `describe_resource` gives sources, access notes and adapter availability. Use the [catalog CLI](catalog.md) for downloads. |
| Read a paper | `read_pdf` extracts one physical page at a time, starting at 1. Follow `next_offset` for long pages. Verify printed page numbers, columns, equations and tables visually. Scans need separate OCR. |
| Read writing and measurements | `list_files` lists one directory. `read_text` reads UTF-8 Markdown, LaTeX, BibTeX, TXT, CSV or effode’s `report.json` in chunks. |
| Produce a table or figure | `make_report` accepts a [measurement CSV](reporting.md#input-contract), metric, optional unit and interval definition. It writes a LaTeX table and manifest in a new directory. Set `figure=true` to include a PNG. |
| Save manuscript text | `write_draft` writes the complete revised text to a fresh `.md`, `.tex` or `.bib` file. Check citations and review source before compiling. |
| Make an editable draft | `create_office` accepts a title and sections with a heading, body and optional PNG path. Choose `.docx` for a manuscript or `.pptx` for a title slide and one slide per section. Text is editable. Figures are images. |
| Revise existing Office files | `read_office` returns paragraph IDs, text and editability hints. Follow `next_start`. Pass IDs, complete expected paragraphs and replacements to `edit_office`. It writes a new copy of the same type. |

Word inspection covers main body paragraphs and tables. PowerPoint inspection covers slide text, groups and tables. The editor supports single-line changes within one text run. It rejects stale text, changes spanning differently stored runs and paragraphs containing unsupported structures. Headers, speaker notes, charts, tracked changes and complex fields are outside the editing workflow. Use short sections, reopen the result in your editor, and check pagination, formatting and slide overflow. Office apps can stay closed while the tools work.

## File access and removal

Use relative paths and new output names under existing folders. The tools reject parent traversal, hidden path components, symbolic links and existing output names. They honor the [read-only dataset setting](storage.md) available to the server process. The workspace limits effode file operations. Other tools in the client can have separate permissions. Use trusted folders and isolate untrusted files before parsing. Copies can retain metadata, embedded objects and external links.

Codex [filters the environment passed to local servers](https://github.com/openai/codex/blob/main/codex-rs/rmcp-client/src/utils.rs). Generated Codex settings forward the variables that locate effode’s dataset policy. Desktop clients may start without shell exports. When you generate a configuration, effode records any active read-only dataset root as an absolute `--protect-datasets` argument. The server protects that tree **and** the read-only tree in its runtime settings. Repeat the flag for additional roots. For a manually registered command, include the flag yourself. Regenerate settings when protected locations change and use filesystem permissions for enforcement across applications.

To disconnect, remove the server entry from the client and restart it. Remove `--zotero` to keep file tools alone. Disable Zotero’s local API separately if other applications no longer need it. Your originals and saved drafts remain in place.

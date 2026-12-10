@AGENTS.md

# Claude Code in effode

Use the shared research and maintenance instructions above. If imports are unavailable, read the adjacent `AGENTS.md` directly.

For dataset or baseline selection, read `effode agent --json` and query `effode catalog list --json`. Present relevant choices before retrieving unselected resources. Inspect a selected entry and its file sizes first. A downstream project can install the bundled skill with `effode agent --install claude`.

Prioritize the researcher’s implementation and reuse the surrounding pipeline. Start from existing measurements for figure or report requests. Include comparison or reproduction work only when relevant. Keep the method, experimental settings, and output locations in the working summary. When delegating trials, give each worker a distinct output location and the same frozen comparison inputs. Check the resulting artifacts before reporting agreement.

For Claude Code or Claude Desktop access to papers, Zotero and editable Office files, follow the [MCP setup guide](docs/mcp.md). Keep the chosen folder and library permissions specific to the researcher's request.

# Open a project bench in the browser

Use `effode ui` when you want the same paper, chat, and verification tools without a coding agent. The interface listens on the local machine only. It calls the same Python APIs as the CLI. The bench uses the dark PaperBase library layout and color set. The sidebar keeps the research-papers PaperBase design. The chat conversation keeps the original MatOpt structure, with that same PaperBase color set. Chat does not open a separate workspace pane.

## Bind a project first

A named project keeps one private vault per research topic. The record and vault live under storage, not in the research Git checkout.

```sh
effode project init retrieval --root . --json
effode papers --project retrieval path --json
effode ui --project retrieval
```

`effode project init` records the existing research directory. It does not create or edit files there. The project vault must stay outside that directory. Open the printed `http://127.0.0.1:8765` address. Stop the server with Ctrl+C.

`--project` and `--vault` cannot be combined. Without `--project`, `effode papers` still uses the [default vault](papers.md).

## What the bench does

- Discover arXiv papers or Hugging Face daily papers and add a hit to the project vault
- Add a paper by arXiv ID, DOI, or a local PDF path
- Search the vault, open a paper, save a private note, star it, and mark it reading
- Refresh tags or the abstract explanation, and keep papers in collections
- Start a new chat, choose Auto, Mat, or Opt, continue earlier chats, and keep the thread in the project store
- Check two expressions or a short claim locally
- Show the resolved storage paths
- Show prepared experiments and baseline trial status saved for this project
- Search the installed catalog without downloading files

Prepare a project experiment with `effode prepare FILE --project NAME`. Plan a project baseline with `effode baseline plan FILE --project NAME`. The bench lists those runs. It does not start a baseline. Launch still needs `effode baseline start DIRECTORY --approved` after the researcher reviews the plan.

The bench does not fetch catalog files or replace the [planning interview](workflow.md). Experiment isolation stays with the [baseline runner](baselines.md). The chat section is the MatOpt workspace. Mat explains and computes, including a local claim check when the message is a closed form. Opt lists the research project and does not edit files. Chat replies use the local [brainstorm](brainstorm.md) scaffold. They stay in the project directory beside the vault, not in the research tree.

## Limits

The server refuses any bind address other than loopback. Mutations require `application/json` and a loopback `Host`. A foreign `Origin` is rejected. `effode ui --config PROFILE` uses that storage profile for vault writes and `/api/paths`. The bench has no login because it is not published. Do not forward the port. Model review stays on the CLI, and only when `DEEPSEEK_API_KEY` is set.

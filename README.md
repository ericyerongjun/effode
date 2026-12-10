# effode

Focus on your research method. Let Codex or Claude Code use effode for datasets, baselines, evaluation, figures and paper drafts.

## Quick setup

Open your research project in **Codex** or **Claude Code** and paste this once.

```text
Set up effode in this project. Use its Python 3.11+ environment or create .venv.
Install git+https://github.com/ericyerongjun/effode.git and respect existing pins.
Run `python -m effode agent --install codex` in Codex or
`python -m effode agent --install claude` in Claude Code.
Preserve local instructions. Read `python -m effode agent --json` and verify
`python -m effode agent --guide experiments` works offline. Skip optional installs.
```

Describe your research question and what you already have. To invoke the skill directly, use **`$effode-research`** in Codex or **`/effode-research`** in Claude Code. If it does not appear yet, start a fresh session in the same project.

[Setup help](docs/index.md) · [Research catalog](docs/resources.md) · [Contribute](CONTRIBUTING.md) · [MIT](LICENSE)

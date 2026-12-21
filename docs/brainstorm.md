# Brainstorm and verify a research idea

Use `effode brainstorm` to structure a discussion about a method, experiment, or paper question. Use `effode verify` for a small local check. Keep method code and private notes in the research project. These commands do not scaffold a project, fetch data, or run an experiment.

## Modes

Mat is explanation and computation. Opt is workspace work. `--mode auto` chooses from the request. An explicit `--mode mat` or `--mode opt` wins. Ambiguous follow-ups can keep `--previous mat` or `--previous opt`.

These commands never edit files. When the mode is Opt, make any approved changes in the research project with the coding agent.

## Brainstorm

```sh
effode brainstorm "How should we ablate the retrieval step?" --json
```

The local result lists candidate hypotheses, controls, missing choices, and next steps. It does not invent measurements. Pass `--notes PATH` only for a private note already in the research project. The file is read, not copied into effode.

If `DEEPSEEK_API_KEY` is set, brainstorm may call DeepSeek for a discussion. Pass `--offline` to skip that call. Without a key, the command still returns the local scaffold and reports `model unavailable`.

## Verify

```sh
effode verify --left "1/2" --right "0.5" --json
effode verify --claim "x^2-1 = (x-1)*(x+1)" --json
```

Local checking compares fractions, short arithmetic or LaTeX-style expressions, sets, and numeric probes. A numeric agreement is evidence, not a proof. Supply `--left` and `--right`, or a `--claim`.

`--model` asks DeepSeek to review the claim when `DEEPSEEK_API_KEY` is set. Without a key, local checking still runs and the model field reports `model unavailable`. Do not invent a key. Treat a model verdict as a review, not a measurement.

## Limits

This path does not replace the [planning interview](workflow.md), [experiments](experiments.md), or [reproduction](reproduction.md). The CLI does not run a chat server, edit the research tree, or install extra math packages. The [localhost bench](ui.md) opens the same discussion as a new chat and keeps follow-ups in that thread. Optional model calls send the supplied question, claim, and notes to DeepSeek.

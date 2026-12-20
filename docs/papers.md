# Discover papers and keep a private vault

Use `effode papers` to search arXiv or Hugging Face daily papers, ingest a paper, and keep metadata in a private vault. PDFs, notes, and the vault database stay in the researcher's storage. They do not belong in Git.

The [localhost bench](ui.md) calls the same Python APIs: `effode.papers.Vault`, `discover_arxiv`, and `discover_huggingface`.

## Storage

Run `effode papers path --json` to see the vault directory. Resolution never writes files.

1. `--vault DIR`
2. `--project NAME`, which uses that project's private vault
3. `EFFODE_PAPERS_DIR`
4. `$EFFODE_HOME/papers` when `EFFODE_HOME` is set
5. `results/papers` from the usual [storage settings](storage.md)

Keep the vault outside the research Git checkout. Do not reuse a repository-local `backend/storage` folder. If datasets are read-only, the vault cannot be created inside that tree.

## Discover

```sh
effode papers topics
effode papers discover --topic RAG --query "memory" --json
effode papers discover --source huggingface --date 2026-12-20 --json
```

arXiv discovery accepts named topics from `effode papers topics` and an optional custom title/abstract query. Hugging Face daily papers work without a token. Set `HF_TOKEN` only when the API requires it.

Discovery does not download PDFs. Import a hit with `effode papers add --arxiv ID`.

## Ingest

```sh
effode papers add --arxiv 2301.07041 --json
effode papers add --doi 10.48550/arXiv.2301.07041 --json
effode papers add --pdf ./local.pdf --json
```

arXiv and DOI ingest fetch public metadata. An arXiv DOI (`10.48550/arXiv.ID`) resolves through arXiv. Other DOIs resolve through Crossref. arXiv ingest also tries to save the PDF under the vault. `--no-download` keeps metadata only. A local PDF is copied into the vault. Install `effode[papers]` when you want extracted PDF text in search. Without that extra, ingest still stores the file and uses the filename or any detected arXiv ID.

Duplicate arXiv IDs or DOIs are rejected.

## Vault

```sh
effode papers list --json
effode papers show 1 --json
effode papers search "agent memory" --json
effode papers note 1 --content "Check the retrieval ablation." --json
effode papers collection create reading --json
effode papers collection add 1 1 --json
```

Search covers titles, abstracts, extracted PDF text, and notes. Keyword search does not need a model or a vector database.

```sh
effode papers update 1 --read-status reading --starred --json
effode papers list --starred --json
```

`--starred` and `--no-starred` set the bookmark. `--read-status` accepts `unread`, `reading`, `read`, or `archived`.

## Tags and explanations

After ingest, effode writes topic tags and an explanation. If `DEEPSEEK_API_KEY` is set, it asks DeepSeek. Without a key, tags come from keyword matches and the explanation is the abstract. A missing key is not an error.

```sh
effode papers tag 1 --json
effode papers explain 1 --json
```

Treat model output as a draft. Check it against the paper.

## Limits

The [localhost bench](ui.md) calls the same vault APIs. Semantic embedding search is not part of the base install. Citation graphs, folder watchers, and committed library snapshots are out of scope.

---
name: kb-export
description: Export the knowledge base for another tool - a Claude Project, NotebookLM, a custom GPT, a vector database or another implementation of the contract - filtered by access group, and explain where to upload the result. Use when someone says "run kb-export", "export for customers", "give me a file for my Claude Project", or "build the chunks for our vector DB".
---

# kb-export

## Steps

1. Ask for the target and the audience group (`public` for anything customers or public agents see).
2. Run the matching export (output in `dist/<group>/`, gitignored):

| Target | Command | Upload |
|---|---|---|
| Claude Project, NotebookLM, custom GPT | `python scripts/export.py --group <g> --format single` | `dist/<g>/kb-<g>.md` plus `dist/<g>/data/*.csv` as project knowledge |
| Vector database / RAG | `python scripts/export.py --group <g> --format jsonl` | `chunks.jsonl` (embed `text`, keep the rest as metadata); `style.jsonl` only as few-shot examples |
| Another app implementing the contract | `python scripts/export.py --group <g> --format md` | the `md/` folder: lossless exchange format |

3. Show `dist/<g>/manifest.json`: commit SHA, doc count, skipped docs (decisions for public, expired docs).
4. Remind them: an export is a copy. When `main` changes, export again (the `kb-export` workflow builds fresh exports on every push to `main` as a downloadable artifact). Publishing anywhere else stays manual.

Flags: `--status valid,in_review` to override the statuses per group; `--include-decisions` to include decision docs in a public export (rarely right).

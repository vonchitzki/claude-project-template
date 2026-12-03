# AGENTS.md

Instructions for every AI agent working in this knowledge base (Claude Code, Codex, Cursor and others). People start with `README.md`.

## 1. Read order

1. `GUIDE.md`: what is here, who owns what.
2. `INDEX.md`: one line per valid doc; each collection's `_index.md` lists every card.
3. The doc itself.

- Exact numbers (prices, parameters, delivery times, contacts) come only from `data/*.csv`, never from memory or from prose.
- Collections and their purpose come from `kb.yaml`, never from assumptions. Folder names may differ from collection keys (`path` vs `key`).
- The contract is `contract/CONTRACT.md`.

## 2. Answering

- Use only docs whose `access` includes the group you answer for.
- For `public` (customers, anyone outside): only `status: valid`.
- For team or owners: you may use `in_review` and `draft`, and you must label them ("in review", "draft").
- Cite the doc's `path` and `id` for every fact.
- Skip anything in `_inbox/`, `_archive/`, `_raw/` or `_attachments/` as a source of answers.
- If the knowledge base has no answer, say so. Don't guess. Open (or suggest) a "Missing answer" issue with the exact question (`.github/ISSUE_TEMPLATE/missing-answer.md`).
- `style` docs show tone only. Never take facts from them.

## 3. Writing

- Never commit to `main`. Work on a branch and open a pull request; CODEOWNERS routes it to the doc owner.
- New material goes to `_inbox/` or to a PR branch as `status: draft`, created with:
  `python scripts/new_doc.py <collection-key> <slug> --type <type> --owner <email> [--subfolder <dir>] [--inbox]`
  Even where drafts are allowed in collections (personal preset), work on a branch.
- One topic per doc. Answer first: the first sentence answers the question the title asks.
- Never restate a fact that has a home: link to it. Numbers go to `data/` where it exists.
- Set `source` when a draft came from a file (e.g. `_inbox/call-2026-11-28.md`).
- Keep `description` to one line of 120 characters or less.

## 4. Changing

- Edit the existing doc instead of creating a parallel one. Search `INDEX.md` and `_index.md` first.
- Never change an `id`. Renames and moves keep it.
- Retire a doc by moving it to the `_archive/` in the same folder with `status: archived`. Never delete.
- After a substantive review, set a new `review_by` (today + the collection's review interval in `kb.yaml`).

## 5. Never

- Secrets, passwords, tokens, API keys.
- Personal data beyond names and roles of owners. In a personal knowledge base: nothing about other people beyond what the owner wrote.
- Raw transcripts or chat logs as knowledge. Verbatim sources go to `_raw/`; distil them into a doc.
- Runtime state (conversations, leads, workflow progress, your own working memory). Use `_state/` (gitignored) if a tool insists on a file.
- Copies of documents that live elsewhere. Link instead.
- `access` wider than the collection allows, or narrower than `narrowest_access` in `kb.yaml`.
- Edits to generated files (`INDEX.md`, `_index.md`, `.github/CODEOWNERS`) by hand.
- Collection names hard-coded in `scripts/`.

## 6. Before finishing any change

```bash
python scripts/validate.py --fix && python scripts/build_index.py
```

Fix every error. Warnings (price in prose, overdue review, duplicates, missing "How people ask") should be fixed or explained in the pull request.

## Doc types

Core: `procedure`, `reference`, `decision`, `index`, `log`, `project`. Presets add more (`question`, `objection`, `case`, `style` in sales-agent; `strategy`, `venture` in personal). Templates with fill-in hints: `doc-templates/`.

## Tools

| Script | Use |
|---|---|
| `scripts/validate.py` | Check the contract. `--fix` for safe autofixes, `--json` for CI |
| `scripts/build_index.py` | Regenerate `INDEX.md`, `_index.md`, `CODEOWNERS`. `--check` in CI |
| `scripts/new_doc.py` | Create a doc from its template with system fields set |
| `scripts/export.py` | Build a copy for one access group: `md`, `single`, `jsonl` |
| `scripts/review.py` | List docs past `review_by` / `valid_until` |
| `scripts/apply_preset.py` | Start a knowledge base from a preset |

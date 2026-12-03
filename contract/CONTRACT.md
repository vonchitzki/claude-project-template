# Knowledge base contract

`contract_version: 1.0`

This contract says how a knowledge base that people and AI agents share is laid out and described. It is shared by every implementation: this Git template, an in-app knowledge base and a separate knowledge app. **Core field names and enum values are fixed.** Presets may add types, fields, groups and collections; they never rename or remove core ones.

The machine-readable files next to this one are the source of truth. This page explains them.

| File | Holds |
|---|---|
| `core.schema.json` | Core frontmatter fields (JSON Schema). No enums: those live in the YAML files |
| `types.yaml` | Core types and their chunk rules |
| `statuses.yaml` | The four statuses, where each may live, what each audience may read and export |
| `access.yaml` | Core access groups and the rule for custom ones |
| `aliases.yaml` | Values from other vocabularies accepted on read, and answer-card labels per language |
| `../presets/*/preset.yaml` | Preset collections, policy, extra types and fields |

## Principles

1. Separate **what is known** (collections), **how agents behave** (`AGENTS.md`, `.claude/`) and **where a workflow is right now** (runtime state, never in the knowledge base).
2. **The engine never names a collection.** Collections are data in `kb.yaml`. Code reads `kb.yaml`.
3. **The kind of document is its `type`, not its folder.** Folders say topic and ownership; search, export and validation filter by type, status and access.
4. `main` is the only valid version. Every copy elsewhere is built from it and stamped with the commit SHA.
5. Agents propose, people approve.

## Three layers

| Layer | Where | Read how |
|---|---|---|
| A. Pinned | `GUIDE.md` (+ `AGENTS.md` for behaviour) | Always loaded by agents |
| B. Exact facts | `data/*.csv`, when the preset enables it | Looked up exactly, never by similarity: prices, parameters, delivery times, contacts |
| C. Retrieved | Docs in collections | Searched; one chunk per card or H2 section |

Runtime state (conversations, leads, workflow progress, agent working memory) is never knowledge and never enters the knowledge base.

## Layout

- `kb.yaml` at the root: workspace, preset, language, policy, groups, owners, collections (in display order).
- One folder per collection. A collection has a stable English `key` (stored in frontmatter) and a `path` (the folder name, which may differ so an existing vault keeps its folders). Subfolders by topic are free; more than two levels gets a warning.
- **System folders start with `_`**. They are never indexed, never exported and never validated as knowledge.

| Folder | Where | Holds |
|---|---|---|
| `_inbox/` | root | raw drops and drafts waiting for a person |
| `_archive/` | inside any folder | retired docs of that folder (`status: archived`, always) |
| `_raw/` | inside any folder | verbatim sources a doc was distilled from |
| `_attachments/` | inside any folder | images and PDFs embedded in docs of that folder |
| `_state/` | root, gitignored | runtime state if a tool insists on a local file |

- Generated files: `INDEX.md`, each collection's `_index.md` (unless a hand-written `index` doc with `generated: false` takes its place) and `.github/CODEOWNERS`.

## Frontmatter

```yaml
id: kb_7f3a91c2          # stable; set once; never changes on rename or move
collection: sales        # a key from kb.yaml (not necessarily the folder name)
type: question
title: Installation price
description: What installation costs and what changes the final amount   # one line, max 120 chars
owner: jana@example.com  # one named person, never a team; listed in kb.yaml owners
status: valid
valid_from: 2026-12-01
review_by: 2027-06-01    # required when policy.require_review_by
access: [public, team]   # defaults from the collection; a doc may only narrow it
language: en
valid_until: null        # only for things that really expire
source: null             # where a draft came from, e.g. _inbox/call-2026-11-28.md
```

A person fills `title`, `description`, `owner` and `type` (in a one-owner knowledge base, `owner` is filled for them). Tools fill the rest.

**References across knowledge bases:** `kb://<workspace>/<id>`. Inside one knowledge base, relative Markdown links are the norm; `kb://` is for links that must survive a move between apps.

**Preset fields:** a preset may declare extra fields with allowed values (for example `stage` and `next` on `project` and `venture`, or a `products` facet whose values come from `data/catalog.csv`). They are validated only where that preset is active.

## Types

Core types (`types.yaml`):

| Type | Used for | Chunk |
|---|---|---|
| `procedure` | Numbered steps | One per H2 |
| `reference` | Facts and explanations to look up | One per H2, 200–500 tokens, split at H3 if longer |
| `decision` | Why something is done this way | One per H2; left out of `public` exports by default |
| `index` | A folder's map: generated `_index.md`, or a hand-written main note (`generated: false`) | Generated: not chunked. Hand-written: like reference |
| `log` | Dated entries: meeting notes, journal, changelog | Whole doc under 600 tokens, else one per H2 |
| `project` | A piece of work with an outcome; fields `stage` (`proposed · active · parked · done · dropped`), `next` | Whole doc under 600 tokens, else one per H2 |

Preset types:

| Preset | Type | Chunk |
|---|---|---|
| sales-agent | `question`, `objection` (answer cards) | One card = one chunk, never split or merged (80–250 tokens) |
| sales-agent | `case` (case study with numbers) | Whole doc under 600 tokens |
| sales-agent | `style` (example conversations) | Separate output, few-shot only, never facts |
| personal | `strategy` (a long-lived plan or thesis) | Like reference |
| personal | `venture` (a venture's main note; `stage` adds `hobby`) | Like a hand-written index |

A preset type used where its preset is not active is an error.

## Statuses

`draft` · `in_review` · `valid` · `archived`. There is no fifth status: "parked" is a `stage`.

- Anything an agent writes starts as `draft`.
- `archived` lives only in an `_archive/` folder, and everything in `_archive/` is `archived`.
- Where `policy.drafts_in_collections` is false, collections on `main` hold only `valid` and `in_review`; drafts wait in `_inbox/` or on a PR branch.
- Agents answering `public` read only `valid`. Team and owner agents may show `in_review` and `draft`, labelled.

## Access

| Group | Who reads |
|---|---|
| `public` | Anyone outside the workspace, including agents that answer them |
| `team` | Members of the workspace |
| `private` | Only the named owners of the workspace |

`kb.yaml` may relabel these and add custom groups between `team` and `private`, each with `narrower_than: team`. Order, widest first: `public`, `team`, custom groups, `private`.

A doc's `access` may only narrow its collection's. GitHub cannot restrict access per file, so **one repo = one narrowest access level** (`narrowest_access`): a team repo holds nothing `private`; a personal knowledge base is a private repo whose docs default to `private`.

## Answer cards (sales-agent)

```markdown
## Question: How much does installation cost?
How people ask: What does it cost with installation? Is installation included?
Answer: 2–5 sentences that make sense on their own. Exact amounts come from data/prices.csv.
Don't use when / hand over: the customer wants a binding quote → book a meeting.
Related: ../products/heat-pump.md, ../delivery/installation.md
```

One topic file may hold several cards, one per H2. Labels map to `question`/`objection`, `phrasings`, `answer`, `handoff` and `related` through `card_labels` in `aliases.yaml`, so cards can be written in the content language.

## Aliases

Stored values are English. Other vocabularies are accepted on read and normalised by `validate.py --fix` (types, statuses, access groups, the folder names `00_inbox`, `99_archive` and `99_archiv`, and `PRUVODCE.md`). Every enum lives in exactly one YAML file, so changing the stored vocabulary is a data change plus a test update, not a code change.

## Exchange format

`export.py --format md` writes docs with their frontmatter unchanged. That folder is the exchange format: any implementation of contract 1.0 must import it without loss. `--format jsonl` writes one chunk per line with `id`, `uri`, `doc_version` (commit SHA), `collection`, `type`, `access`, `status`, `language`, `valid_until`, `path` and a contextual header `[name] · [type] · [title] · [description] · [section]`.

## Implementing the contract in your own app

1. Read `kb.yaml`, `contract/*.yaml` and the active preset. Never hard-code collections or enum values.
2. Accept the frontmatter above; keep unknown fields when you write a doc back.
3. Treat `_`-prefixed folders as system folders.
4. Apply the status and access rules when answering and exporting.
5. Round-trip the `md` export without changing a byte of frontmatter you did not mean to change.

## Versioning

Minor versions (1.x) only add: new optional fields, preset types, aliases. A major version may change core fields or enums and comes with a migration note. `kb.yaml` `contract_version` must share the major version of `contract/`.

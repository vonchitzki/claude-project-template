# Yulius

**Single source of truth and proof for your team and AI.** *Veni, Vidi, Verifi.*

The knowledge base starter behind the future [Yulius.app](https://yulius.app).

**A knowledge base your team, your customers' agents or just you and your AI share, that stays current.**

Plain Markdown files in a GitHub repository, a short contract that says what every file must carry, and a handful of scripts and GitHub Actions that keep it honest. Set it up with Claude in about 15 minutes.

## Why it looks like this

Shared knowledge bases fail in six ways. Each part of this template prevents one:

| Failure | What prevents it |
|---|---|
| Nobody knows what is still true; agents repeat stale answers | Every doc has an `owner` and a `review_by` date; a weekly Action opens a review issue; replaced docs move to the `_archive/` next to them |
| People and agents read different copies | `main` is the only valid version; every export is built from it and stamped with the commit |
| Agents write junk, or people stop trusting edits | Agents propose, people approve: agents write only to `_inbox/` or a pull request, routed to the doc owner |
| Nobody can find anything | One topic per doc, a one-line description, a generated `INDEX.md`, answers first |
| Every tool needs its own instructions | One `AGENTS.md` for every agent (Claude Code, Codex, Cursor...); `CLAUDE.md` just imports it |
| Gaps stay invisible | When the knowledge base can't answer, a "Missing answer" issue is opened; closing it means writing the answer |

## Three presets, one engine

| Preset | For | Starts with |
|---|---|---|
| `team` | A company's internal knowledge: onboarding, procedures, decisions | `intro/`; add strategy, product, delivery, people, finance, IT when you have content |
| `sales-agent` | What a customer-facing AI agent may say, plus the team's notes behind it | `company/`, `products/`, `sales/`, `delivery/`, `terms/`, `internal/`, and `data/` for prices |
| `personal` | One person's private knowledge: life areas, ventures, reading, journal, meetings | `life/`, `ventures/`, `library/`, `journal/`, `meetings/` (use a private repo) |

The repo ships with a **fictional** example company, Brightwater Heat Pumps Ltd., built with the `sales-agent` preset, so you can see a filled knowledge base before you write your own.

## 15-minute start

1. Click **Use this template** at the top of this page and create your repository (private for anything internal or personal).
2. Open it in [Claude Code](https://claude.com/claude-code) (terminal, desktop app or VS Code).
3. Say **"run kb-setup"**. Claude asks which preset fits, removes the example company if you want, and interviews you: what the knowledge base is for, who owns what, how often to review, which language.
4. Claude opens your **first pull request**. Read it, merge it. That's a working knowledge base.

Without Claude: `python scripts/apply_preset.py --list`, then `python scripts/apply_preset.py <preset> --workspace <slug> --name "<name>"`. Needs Python 3.10+ and `pip install pyyaml`.

## Contributing without git

- **GitHub web editor:** open a doc, press the pencil, edit, choose "Create a new branch and start a pull request". The doc owner is asked to review automatically.
- **Obsidian:** open the repository folder as a vault and sync with the Obsidian Git plugin. Folders and links work as they are.
- **Just ask Claude:** "add a card about delivery times", or drop call notes, emails or website text into `_inbox/` and say "run kb-intake". Claude writes drafts on a branch and opens a pull request for the owner.

## Connecting agents

- **Agents working in the repo** read `AGENTS.md`: read order, what they may answer for whom, how they may write.
- **Claude Projects, NotebookLM, custom GPTs:** `python scripts/export.py --group public --format single` writes one Markdown file (plus `data/*.csv`) to upload. Or say "run kb-export".
- **Vector databases / RAG:** `--format jsonl` writes one chunk per line: answer cards whole, reference docs per section, each with a header and metadata (`uri`, `type`, `access`, `status`, commit SHA). Example conversations go to a separate `style.jsonl`.
- Every push to `main` builds fresh exports for each access group as a downloadable workflow artifact. Publishing them anywhere is up to you.

## What's in the repo

```
kb.yaml          your settings: preset, owners, collections, access groups, review interval
GUIDE.md         the one page every agent loads first
INDEX.md         generated list of every valid doc
AGENTS.md        rules for every AI agent; CLAUDE.md imports it
<collection>/    one folder per collection from kb.yaml, with a generated _index.md
data/            exact facts as CSV: prices, catalog, facts (when the preset uses it)
_inbox/          drops waiting for a person; never indexed or exported
contract/        the contract: CONTRACT.md plus machine-readable YAML and JSON Schema
presets/         team, sales-agent, personal
doc-templates/   one template per document type, with fill-in hints
scripts/         validate, build_index, export, new_doc, review, apply_preset
.github/         checks on every pull request, weekly review, exports on main
.claude/skills/  kb-setup, kb-intake, kb-ask, kb-review, kb-export, kb-audit
```

## The contract in short

Every doc is a Markdown file with a short header:

```yaml
id: kb_7f3a91c2          # stable, set by the tools
collection: sales        # a collection from kb.yaml
type: question           # procedure, reference, decision, index, log, project (+ preset types)
title: Installation price
description: What installation costs and what changes the final amount
owner: jana@example.com  # one named person
status: valid            # draft, in_review, valid, archived
valid_from: 2026-12-01
review_by: 2027-06-01
access: [public, team]   # public, team, private (+ your own groups)
language: en
```

You fill the title, description, owner and type; the tools fill the rest. `python scripts/validate.py` checks every rule and runs on every pull request. Full contract: [contract/CONTRACT.md](contract/CONTRACT.md).

**Implement the contract in your own app.** The contract is deliberately small and tool-independent: field names and values are fixed, folders starting with `_` are system folders, and the `md` export is a lossless exchange format. An app that reads the same files can serve the same knowledge base.

## FAQ

**Why GitHub?** Free history of every change, pull requests as the approval step, owners routed automatically, Actions for checks and reminders, and plain files any agent can read. No database to run.

**Where does private material go?** GitHub can't hide single files, so one repository has one most-restricted audience (`narrowest_access` in `kb.yaml`). Keep management-only or personal material in a separate private repository built from the same template. The validator stops `private` docs from landing in a team repository.

**Other languages?** Write content in any language and set `language`. Answer-card labels exist in English and Czech (`contract/aliases.yaml`, easy to extend). Stored field values stay English so every tool agrees; Czech values are accepted and normalised by `validate.py --fix`.

**I already have an Obsidian vault.** Keep your folders: in `kb.yaml` each collection has a stable `key` and a `path`, so `life` can live in `20_Life/`. Add the header to notes as you bring them in; `validate.py --fix` fills the system fields.

**What does "agents propose, people approve" mean in practice?** In team and sales-agent knowledge bases a `draft` cannot be merged into a collection: the owner switches it to `valid` in the pull request. Personal knowledge bases allow drafts in place.

## Credits

Built by [Yuri Vonchitzki](https://vonchitzki.com), who uses it in his businesses and for his clients.

The previous version of this template (a `.claude/` folder layout for code projects) is preserved under the git tag `v1-dot-claude`; see [docs/legacy/](docs/legacy/).

## License

MIT. Use it, adapt it, ship it.

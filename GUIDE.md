# Guide

**Brightwater Heat Pumps Ltd. is a fictional example company** (preset `sales-agent`). It shows how this template works. Run the `kb-setup` skill to replace it with your own.

Brightwater designs, fits and services air-source heat pumps for homes. People and AI agents both read this knowledge base. `main` is the only valid version.

## What is here

| Folder | What | Owner | Who reads |
|---|---|---|---|
| `company/` | Who we are, why us | Alex Moore | Customers, Team |
| `products/` | One doc per heat pump model | Jana Rivers | Customers, Team |
| `sales/` | Answer cards, objections, a case, a tone example | Jana Rivers | Customers, Team |
| `delivery/` | From enquiry to installation | Tom Hale | Customers, Team |
| `terms/` | Warranty and quote terms | Jana Rivers | Customers, Team |
| `internal/` | Internal rules and reasons | Alex Moore | Team |
| `data/` | Exact facts: prices, models, company facts | per row | per CSV |

`INDEX.md` lists every valid doc (generated). Owners and their GitHub handles are in `kb.yaml`.

## How to ask

- **People:** ask Claude ("run kb-ask: how long does installation take?") or open `INDEX.md`.
- **Agents:** follow `AGENTS.md`. Exact numbers only from `data/`. Customer answers use only `valid` docs open to `public`.
- **No answer?** Open a "Missing answer" issue with the exact question.

## How to change something

Edit the doc in a pull request; its owner reviews it. Drop raw material (call notes, emails, PDFs as text) into `_inbox/` and ask Claude to run `kb-intake`.

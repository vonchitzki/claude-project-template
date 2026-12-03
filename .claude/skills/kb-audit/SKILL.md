---
name: kb-audit
description: Audit this knowledge base against its contract - compliance, ownership coverage, freshness, gap backlog, agent instructions consistent across AGENTS.md and CLAUDE.md, no hard-coded collections in scripts. Use when someone says "run kb-audit", "audit the knowledge base", "is our KB healthy", or before handing the repo to a new owner.
---

# kb-audit

The knowledge base version of the v1 `.claude/` audit checklist (see `docs/legacy/`).

## Run

```bash
python scripts/validate.py --json
python scripts/build_index.py --check
python -m pytest -q
python scripts/review.py
```

## Checklist

```
Contract
□ validate.py: 0 errors; every warning explained or fixed
□ kb.yaml contract_version matches contract/ (same major version)
□ No preset type used outside its preset; no unknown enum values
□ Every enum lives once in contract/*.yaml or presets/*/preset.yaml (no copies in docs or code)
□ scripts/ name no collection key (E_HARDCODED) — the engine reads kb.yaml

Structure
□ GUIDE.md under ~400 tokens and matches kb.yaml collections and owners
□ INDEX.md, _index.md, CODEOWNERS up to date (build_index.py --check)
□ No knowledge in _inbox/ older than two weeks; raw sources only in _raw/
□ Retired docs in _archive/ with status archived; nothing deleted

Ownership
□ Every collection has an owner; every owner has a github handle
□ No doc owned by someone who left (check kb.yaml owners)
□ CODEOWNERS routes every collection

Freshness and gaps
□ No doc past review_by for more than one review interval
□ No valid_until in the past
□ missing-answer issues older than 14 days: listed, assigned

Access
□ narrowest_access matches who can read the GitHub repo
□ No doc wider than its collection; nothing private in a team repo
□ Public exports contain no decision, draft, in_review or team-only content

Agent instructions
□ CLAUDE.md only imports AGENTS.md (plus at most 5 Claude-specific lines)
□ AGENTS.md rules match CONTRACT.md (read order, statuses per group, write path)
□ Skills in .claude/skills/ match the scripts' current flags
□ .gitignore covers CLAUDE.local.md, .claude/settings.local.json, .env*, _state/, dist/
```

Report: a table of failed items with the file and the fix, most severe first.

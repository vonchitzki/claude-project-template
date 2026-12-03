---
name: kb-setup
description: Set up this knowledge base for a new owner. Use when someone has just created a repo from this template, says "run kb-setup", "set up the knowledge base", "start my knowledge base", wants to pick a preset (team, customer-facing sales agent, personal), or wants to remove the fictional Brightwater example and start with their own content.
---

# kb-setup

Turn the template into the owner's own knowledge base in one conversation. Ask short questions, one block at a time; never invent facts about their business.

## 1. Pick a preset

Run `python scripts/apply_preset.py --list` and explain the three presets in one line each:

- `team`: a company's internal knowledge (onboarding, procedures, decisions).
- `sales-agent`: what a customer-facing AI agent may say, plus the team's notes behind it.
- `personal`: one person's private knowledge (life areas, ventures, reading, journal, meetings). Needs a **private** GitHub repo.

Ask which fits. If unsure, ask who will read the answers: customers → sales-agent; colleagues → team; only them → personal.

## 2. Remove the example (on request)

The repo ships with a fictional company (Brightwater Heat Pumps Ltd., preset sales-agent). Ask before removing. To remove it, on a new branch:

```bash
git switch -c kb-setup
git rm -r --quiet company products sales delivery terms internal _inbox/call-2026-11-28.md data INDEX.md .github/CODEOWNERS GUIDE.md kb.yaml
```

Show the list of files first and wait for a yes.

## 3. Apply the preset

```bash
python scripts/apply_preset.py <preset> --workspace <slug> --name "<display name>" \
  --owner-email <email> --owner-name "<name>" --owner-github <handle>
```

`workspace` is a lowercase slug (used in `kb://<workspace>/<id>` links). The script is idempotent and never overwrites content.

## 4. Interview (5–10 short questions)

Ask, then write the answers into `kb.yaml` and `GUIDE.md`:

1. In 5–10 lines: what is this knowledge base for, and who reads the answers?
2. Who owns which collection? (one named person each, with email and GitHub handle → `owners` and each collection's `owner`)
3. Do you need extra access groups (e.g. `management`, `partners`)? Each needs `narrower_than: team`; raise `narrowest_access` only if the repo itself is restricted to that group.
4. How often should docs be reviewed? (`policy.review_interval_days`; per collection `review_interval_days` where different)
5. Content language? (`language`; card labels exist for en and cs in `contract/aliases.yaml`)
6. Which optional collections have content already? Move only those from `optional_collections` to `collections` and create the folder.
7. Existing folders to keep (e.g. an Obsidian vault)? Map them with `path` instead of renaming.

Keep `GUIDE.md` under ~400 tokens: what is here, who owns what, how to ask.

## 5. First content

Write the basics of the first collection with `scripts/new_doc.py` from what the owner told you (status `draft`; they approve it to `valid`).

## 6. Check and hand over

```bash
python scripts/validate.py --fix && python scripts/build_index.py && python -m pytest -q
```

Fix every error, commit on the branch, open a pull request. End with the **first 10 docs worth writing** for this preset (from `first_docs` in `presets/<preset>/preset.yaml`, adapted to what you learned).

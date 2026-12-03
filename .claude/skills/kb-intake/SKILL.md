---
name: kb-intake
description: Turn raw material dropped in _inbox/ (call notes, meeting transcripts, emails, website text, PDFs converted to text) into typed draft docs in the right collections on a new branch, with numbers extracted to data/, and open a pull request for the owners. Use when someone says "run kb-intake", "process the inbox", or drops files into _inbox/.
---

# kb-intake

Agents propose, people approve. You turn raw material into drafts; owners decide what becomes knowledge.

## Steps

1. `git switch -c intake/<date>-<topic>`.
2. List `_inbox/`. For each file, read it fully and decide what knowledge it contains. Ignore chit-chat and anything about named customers or other private people.
3. Check `INDEX.md` and the collection `_index.md` files first. **Prefer editing an existing doc** over creating a new one.
4. For each new topic, pick the collection (from `kb.yaml` descriptions) and the type (`contract/types.yaml` plus the preset's types), then create the draft:
   ```bash
   python scripts/new_doc.py <collection-key> <slug> --type <type> --owner <collection owner> \
     --subfolder <topic> --source _inbox/<file> --title "..." --description "..."
   ```
   Fill the body: answer first, one topic per doc, cards 80–250 tokens with a "How people ask" line.
5. **Numbers** (prices, durations, specs, contacts): add or update rows in `data/*.csv` (where `data/` exists) and reference the row from the doc. Mark every new or changed row in the PR description as "needs human check". Never put a price in prose.
6. **Verbatim sources:** if the preset keeps them (meetings in personal), move the raw file to the target folder's `_raw/` and link to it. Otherwise leave it in `_inbox/` and say so in the PR; the owner deletes it after merge. Never move raw files into a collection as knowledge.
7. Run `python scripts/validate.py --fix && python scripts/build_index.py`. In team and sales-agent knowledge bases the drafts make validation fail with `E_STATUS_LOCATION`: that is the merge gate. Every other error must be fixed.
8. Commit and open a PR (`gh pr create`) using `.github/pull_request_template.md`. List each draft, its source, and the data rows to check. CODEOWNERS requests the owners' review.

Tell the owner: to approve a draft, set `status: valid` (or `in_review`) in the PR and merge.

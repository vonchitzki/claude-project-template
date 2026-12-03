---
name: kb-ask
description: Answer a question from this knowledge base only, with citations, following AGENTS.md rules, and open a missing-answer issue when the knowledge base has no answer. Use when someone says "run kb-ask", "ask the knowledge base", "what does our KB say about...", or asks a question about the company, its offer or processes (or, in a personal KB, the owner's notes).
---

# kb-ask

## Steps

1. Decide the audience group: `public` if the answer goes to a customer or anyone outside; otherwise `team` (or the owner, in a personal KB). Ask if unclear.
2. Read `GUIDE.md`, then `INDEX.md`, then the relevant collection `_index.md` to find candidate docs. Use `grep -ril` over the collection folders for words from the question. Skip `_inbox/`, `_archive/`, `_raw/`, `_attachments/`.
3. Keep only docs whose `access` includes the group. For `public`: only `status: valid`. For team/owner: label anything `in_review` or `draft`.
4. Exact numbers: look up the row in `data/*.csv` (respect an `access` column if present). Never compute or recall a price.
5. Answer in 2–5 sentences, then cite each source as `path` (`id`). If a card has a "Don't use when / hand over" line that applies, say who to hand over to.
6. **No answer?** Say plainly that the knowledge base does not cover it. Do not guess. Offer to open an issue, and on yes:
   ```bash
   gh issue create --label missing-answer --title "Missing answer: <exact question>" \
     --body-file <filled copy of .github/ISSUE_TEMPLATE/missing-answer.md>
   ```
   Never include customer names or contact details in the issue.

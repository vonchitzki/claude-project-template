---
name: kb-review
description: Review the knowledge base for freshness and quality on demand - docs past review_by or valid_until, open gaps, likely duplicates, empty folders, cards without "How people ask", oversized docs, collections nobody owns. Use when someone says "run kb-review", "what is out of date", "review the knowledge base", or before a quarterly clean-up.
---

# kb-review

Does on demand what `.github/workflows/kb-review.yml` does every Monday, plus suggestions.

## Steps

1. `python scripts/review.py` (or `--json`) lists docs past `review_by` or `valid_until`, with owners.
2. `python scripts/validate.py --json` and summarise the warnings: `W_DUPLICATE` (merge candidates), `W_NO_HOW_ASK`, `W_PRICE`, `W_NESTING`, `W_CONFLICT`, `W_EXPIRED`, `W_REVIEW_OVERDUE`.
3. Gaps: `gh issue list --label missing-answer --state open` and flag those older than 14 days.
4. Look for:
   - collections in `kb.yaml` with no `owner`, or owners missing a `github` handle;
   - empty collection folders and optional collections nobody has started;
   - docs over size (cards over 250 tokens are errors; reference sections over ~500 tokens should split at H3);
   - drafts lingering in `_inbox/` for more than two weeks.
5. Report as a short table per owner: what is due, what to merge, what to write. Offer to open the review issues now: `python scripts/review.py --github` (needs `gh` auth and `issues: write`).

---
name: Outdated doc
about: A doc is past its review date or no longer true
title: "Review due: <title>"
labels: kb-review
assignees: ''
---
**Doc:** `<path>` (`<id>`)
**Owner:** <owner>
**Why:** <reason> (since <date>)

### What the owner does
- [ ] Read the doc. Is it still true?
- [ ] Still true: set `review_by` to a new date (today + review interval) in a pull request.
- [ ] Partly wrong: fix it in a pull request and set a new `review_by`.
- [ ] No longer true: move it to `99_archive/` with `status: archived`. Never delete.

The weekly kb-review workflow closes this issue once the doc is no longer due.

---
id: kb_5e02bb
collection: intro
type: procedure
title: Onboarding a new team member
description: First-week steps to get a new colleague reading and improving this knowledge base
owner: alex@example.com
status: valid
valid_from: 2026-12-01
review_by: 2027-06-01
access: [team]
language: en
valid_until: null
source: null
---
Use this in a new colleague's first week. Alex runs steps 1–3; the colleague does the rest.

## Day 1: access
1. Add the colleague to the GitHub organisation with write access to this repository.
2. Add them to `owners` in kb.yaml only if they will own docs (one named person per doc).
3. Share the link to GUIDE.md and ask them to read it and INDEX.md.

## Days 2–3: read
1. Read intro/glossary.md and intro/who-is-who.md.
2. Read the `people` map (people/_index.md) and every card in 03_questions/ and 04_objections/.
3. Ask the knowledge base three questions a customer asked you this week. Note any it cannot answer.

## Days 4–5: contribute
1. For each unanswered question, open a "Missing answer" issue (GitHub, Issues, New issue).
2. Pick one and write the card: in GitHub's web editor, or ask Claude to run kb-intake on your notes.
3. Open a pull request. The doc owner reviews it; once merged it is live for every agent.

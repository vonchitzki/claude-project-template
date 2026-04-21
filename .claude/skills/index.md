# Skills — Trigger Map

This file is required. It explicitly maps conditions to skills.
Triggering logic must never be implicit — if it isn't listed here,
it does not run automatically.

---

## Trigger map

| Condition | Skill | Notes |
|---|---|---|
| Any file in `/auth` or `/security` modified | `security-review` | Runs before commit |
| PR targeting `main` branch | `security-review` | Required gate |
| `/project:deploy` command invoked | `deploy` | Requires `environment` flag |

---

## Adding a new skill

1. Create a folder under `skills/` named after the skill
2. Add a `SKILL.md` inside that folder with the skill definition
3. Add a row to the trigger map above mapping the condition to the skill name

## Rules

- Skills are auto-invoked by Claude Code when the listed condition is met
- A human can also invoke any skill manually by referencing it by name
- Skills must not modify `rules/`, `context/`, or `schemas/` without
  explicit human approval
- Every skill in this folder must have a row in this trigger map, even
  if it is manual-only (`trigger: manual`)

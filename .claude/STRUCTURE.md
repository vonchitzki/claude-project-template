# .claude/ Structure

This file describes what each folder is for and what belongs where.
Read this before editing anything else in this directory.

---

## Folder map

| Folder | Answers the question | Changes how often |
|---|---|---|
| `rules/` | How should Claude behave? | Rarely |
| `context/` | What should Claude know? | Occasionally |
| `schemas/` | What must Claude produce? | Occasionally |
| `commands/` | What can a human trigger? | Rarely |
| `agents/` | Who does what autonomously? | Occasionally |
| `skills/` | What triggers automatically? | Rarely |
| `protocols/` | How do agents talk to each other? | Rarely |
| `memory/` | Where is the workflow right now? | Every run |

---

## `rules/`
Behavioural instructions. How Claude acts — coding style, brand voice,
API conventions, QA checklists. Slow-changing. Committed to git.
Applied across all tasks unless overridden by a specific agent.

Not for: domain facts about your business or project. That's `context/`.

---

## `context/`
Persistent project knowledge. What Claude needs to know — brand voice,
topic taxonomies, audience definitions, approved sources. Domain
grounding, not behavioural instruction.

Not for: instructions on how to act. That's `rules/`.

---

## `schemas/`
Output shape definitions. The exact structure of every artefact that
feeds into a downstream pipeline. Machine-readable where possible.
Every agent that produces structured output must reference a schema.

---

## `commands/`
Human-triggered slash commands. Each `.md` file becomes a
`/project:filename` command in Claude Code. Use for actions that
should only run when a person explicitly asks.

Each file must state: purpose, required inputs, expected output,
and any preconditions.

---

## `agents/`
Subagent personas. Each file defines an isolated agent with its own
role, instructions, and boundaries. Agents do not share state unless
explicitly passed via `protocols/`.

Each agent file must declare: role, scope, input, output (schema
reference), and trigger condition if applicable.

---

## `skills/`
Auto-invoked workflows. Claude Code triggers these automatically when
conditions are met. Each skill is a folder containing a `SKILL.md`.

`skills/index.md` is required — it explicitly maps conditions to skills
so triggering logic is never implicit.

---

## `protocols/`
Agent-to-agent communication contracts. How agents hand off work to
each other — payload format, expected fields, error handling.
Essential for multi-agent orchestration.

---

## `memory/`
Runtime state only. The only folder that changes between runs.
Gitignored. Contains whatever agents need to resume a workflow or
avoid repeating completed steps.

Never put instructions or knowledge here. That belongs in `rules/`
or `context/`.

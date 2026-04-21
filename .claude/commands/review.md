---
command: review
description: Review the current branch or specified files for correctness, security, and style
---

# Review

## Purpose
Perform a structured code review of staged changes, a branch diff, or
a specific file. Produces a prioritised list of issues.

## Required inputs
- `scope` — one of:
  - `staged` — review only staged changes
  - `branch` — review all commits on the current branch vs. `main`
  - `file:<path>` — review a specific file

## Expected output
Structured review report following `.claude/schemas/review-output.json`
(if it exists), otherwise:

- Summary: total issues by severity
- Issues list: location, severity (CRITICAL / HIGH / MEDIUM / LOW),
  description, suggested fix

## Preconditions
- Repository must be in a clean state (no merge conflicts)
- For `branch` scope: branch must be checked out

## Steps

1. Read `.claude/rules/code-style.md` before reviewing any code.
2. Check for security vulnerabilities first (see `agents/security-auditor.md`
   if it exists).
3. Check for logic correctness.
4. Check for style compliance against `rules/code-style.md`.
5. Produce the structured summary.
6. Do not modify any files — this command is read-only.

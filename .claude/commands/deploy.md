---
command: deploy
description: Deploy the project to the target environment
---

# Deploy

## Purpose
Deploy the current build to the specified environment. Requires explicit
human invocation — never triggered automatically.

## Required inputs
- `environment` — one of: `dev`, `staging`, `prod`
- `version` — semantic version tag (e.g. `1.2.3`)

## Expected output
- Deployment confirmation with URL and version
- Updated `.claude/memory/state.json` with deployment record

## Preconditions
- All tests must pass
- `settings.env.json` must have `"publish": true` for the target environment
- Production deployments require explicit confirmation before proceeding

## Steps

1. Read `settings.env.json` — verify `publish` is `true` for the target
   environment. Abort if not.
2. Run the test suite. Abort on any failure.
3. Build artefacts for the target environment.
4. Prompt for confirmation if `environment` is `prod`.
5. Deploy to the target environment.
6. Write deployment record to `.claude/memory/state.json`:
   ```json
   {
     "last_deploy": {
       "environment": "<env>",
       "version": "<version>",
       "timestamp": "<ISO 8601>"
     }
   }
   ```
7. Report the deployment URL and version.

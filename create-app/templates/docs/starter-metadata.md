# Starter Metadata Ownership

The generator rewrites project identity in the files below and updates internal Go imports.
It also renders the display name in the root README.

## Workflow baseline

`.starter.json` records the generator package name and version, format version 1 and SHA-256
digests of generated workflow files. Paths use forward slashes. The manifest covers the root
and backend agent instructions, skills, native agent definitions, scripts, OpenSpec conventions
and schemas. It excludes application code, IDE mirrors, change records and project-specific
OpenSpec configuration. Keep this snapshot in version control to identify later customizations.

## Backend Metadata

- `backend/go.mod`
  - owns the backend module path
- `backend/.golangci.yml`
  - owns `gofumpt.module-path`, `goimports.local-prefixes`, and `depguard` DDD layer module
    paths, which decide how the project's own imports are grouped and guarded
- `backend/Makefile`
  - owns the default backend binary name
- `backend/cmd/main.go`
  - owns the CLI `Use` value and backend short description
- `backend/conf/conf.go`
  - owns the default backend app name and environment variable prefix
- `backend/etc/config.dev.yaml`
  - owns the development default app name
- `backend/etc/config.prod.yaml`
  - owns the production default app name

## Frontend Metadata

- `frontend/package.json`
  - owns the frontend package name
- `frontend/package-lock.json`
  - mirrors the frontend package name used by package managers
- `frontend/index.html`
  - owns the browser title shown for the starter app

## OpenSpec Metadata

- `openspec/config.yaml`
  - is fully rewritten by `src/openspec.js` with the project name, module path and tech
    stack; the template copy is a placeholder

## Replacement Policy

The initialization workflow is intentionally narrow:

- it updates repository identity and metadata
- it does not rename the `sample` feature into a user-specific business domain
- it does not generate optional stacks such as databases, auth providers, or CI variants

That scope keeps the starter deterministic and easy to verify.

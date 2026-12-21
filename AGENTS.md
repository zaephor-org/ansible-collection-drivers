# AGENTS.md

Guidance for automation agents working in this repository.

## Build

Build the collection from the repository root:

```bash
ansible-galaxy collection build .
```

This writes `zaephor-drivers-<version>.tar.gz`. The artifact excludes `.github/`, `tests/`, and `docs/` (see `build_ignore` in `galaxy.yml`).

Install a build into a scratch path to check it:

```bash
ansible-galaxy collection install ./zaephor-drivers-*.tar.gz -p /tmp/collections
```

## Payload rules

- No real hostnames, endpoints, credentials, tokens, or infrastructure identifiers in any file, including examples. Use placeholder values (`example.com`, `changeme`, dummy addresses).
- Default to idempotent, non-destructive Ansible content once content lands.

## Shared skeleton

The directory layout under `plugins/`, `roles/`, `playbooks/`, and `docs/` is shared scaffolding for all future content. Keep existing plugin type directories in place; add new content inside the appropriate type directory instead of renaming or repurposing them. The `.gitkeep` files only exist to keep empty directories in git — remove one only when you add real content to that directory.

`galaxy.yml` (`version`, `build_ignore`) and `meta/runtime.yml` (`requires_ansible`) are shared collection-wide configuration; changing them affects every consumer.

Changelog entries for user-visible changes go in `changelogs/fragments/` following `changelogs/config.yaml`.

## Not in scope yet

Lint and test commands arrive with the dedicated pull requests; CI with the workflow pull request. Do not add alternate lint/test tooling here in the meantime.

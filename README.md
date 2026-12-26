# zaephor.drivers

An Ansible collection providing hardware and platform drivers.

The repository currently holds the collection skeleton only: the layout,
changelog conventions, the test scaffolds, and the documentation that
driver content will land in. No plugins or roles are distributed yet, and
nothing below should be read as a claim that any exist.

## Requirements

- ansible-core `>=2.21.0` on the controller.

## Installation

The collection is installed from git. It is not published to Ansible
Galaxy, and no Galaxy publish exists.

```console
$ ansible-galaxy collection install "git+https://github.com/zaephor-org/ansible-collection-drivers.git,main"
```

Tags are created by the release pipeline (see
[Changelog and releases](#changelog-and-releases)); install any branch
or commit ref with the same `,<ref>` syntax.

## Usage

Nothing is distributed yet, so there is nothing to invoke. This section
will document the content once it lands. Playbooks use the collection's
fully qualified names under `zaephor.drivers`:

```yaml
---
- name: Drive supported hardware
  hosts: all
  tasks: []
```

## Testing

The test scaffolds run before any plugin content exists:

- **Unit** — `pytest` from the repository root collects `tests/unit/` and
  checks the collection metadata that neither ansible-galaxy nor
  ansible-test verifies, and that the tool pins agree between
  `requirements.txt`, `.pre-commit-config.yaml` and the CI workflow. Needs
  `pytest` and `PyYAML`.
- **Sanity** — `tests/run-sanity.sh` stages the tree under an
  `ansible_collections/zaephor/drivers` layout and runs `ansible-test
  sanity` there; ansible-test refuses to run against a plain checkout, and
  the staged copy also makes it test every file instead of only the changed
  ones. Needs `ansible-core`.
- **Molecule** — `molecule test` from the repository root runs the
  `default` scenario under `molecule/` (see
  [molecule/README.md](molecule/README.md)). With no role to test yet, its
  converge and verify playbooks only print that no role was tested. Needs
  `molecule` and `ansible-core`.
- **Integration smoke** — `pytest tests/integration` applies every playbook
  under `tests/integration/targets/` twice against the hosts parsed from
  the inventory in `tests/integration/hosts` (or the file or directory in
  `DRIVERS_INVENTORY`) and requires the second application to change
  nothing. It skips with a printed reason while the committed inventory
  declares no real host — no hosts at all, or only the reserved
  `example.com` placeholders — so it never passes on nothing. An inventory
  named in `DRIVERS_INVENTORY` never skips: one that is missing,
  unparseable, or without a real host fails the run, as does a host that
  cannot be reached.

## Linting

The lint configs are `.yamllint`, `.ansible-lint`, `.github/actionlint.yaml`
and the `ruff` section of `pyproject.toml`. yamllint's line length matches
what ansible-lint enforces, and ruff's matches the pep8 check in
ansible-test sanity, so all four tools exit zero over the whole tree:

- `yamllint .`
- `ruff check .`
- `ansible-lint`
- `actionlint`
- `pre-commit run --all-files` — the same four checks as pre-commit hooks

Every lint and test tool is pinned exactly in `requirements.txt`, mirrored
in `.pre-commit-config.yaml`, and — for actionlint — in the CI workflow.
`.github/dependabot.yml` proposes updates for `requirements.txt` and the
pinned actions; Dependabot's pre-commit ecosystem could also bump the hook
revisions, but they are bumped by hand to match `requirements.txt` so that
one tool version lands as one change. The actionlint release (version and
checksum) is bumped by hand too, and the unit tests fail on drift.
actionlint is not a pip package: install its pinned release by
downloading the release tarball and verifying it against the published
checksum, as the CI lint job does, outside the working tree. The
`actionlint` pre-commit hook builds the same pinned release from
source, which requires a Go toolchain; Go is preinstalled on GitHub
runners.

## Changelog and releases

Changelog entries live in `changelogs/fragments/` as antsibull-changelog
fragments; `changelogs/config.yaml` declares the sections they may use
and the assembled outputs (`changelogs/changelog.yaml`,
`CHANGELOG.rst`). Lint the fragments against the config with
`antsibull-changelog lint`.

The release cycle is automated; approving and merging one pull request
is the only human action in it. Merges to the default branch make the
release workflow keep exactly one open release pull request (branch
`release/next`) that bumps `version` in `galaxy.yml` and assembles
`changelogs/changelog.yaml` and `CHANGELOG.rst` from the fragments in
`changelogs/fragments/` with `antsibull-changelog release`. The next
version follows the fragments since the last tag: `major_changes` or
`breaking_changes` bumps the major version, `minor_changes` the minor
version, and anything else the patch version; with no tag yet the first
release is the version `galaxy.yml` declares.

Merging that pull request is the release: the workflow tags `vX.Y.Z` on
the merge commit, builds the collection artifact with
`ansible-galaxy collection build`, and publishes a GitHub release whose
notes are the `vX.Y.Z` changelog section and whose asset is the built
tarball. Galaxy is not a distribution path; git install stays the only
one.

CI does not run automatically on the release pull request: it is opened
and updated with the repository's default `GITHUB_TOKEN`, so the `ci.yml`
runs it creates start in an approval-required state and a maintainer can
start them with "Approve workflows to run". No secret-backed token is
used; the release gate is the review and merge of the pull request
itself.

One-time repository setup: enable "Allow GitHub Actions to create and
approve pull requests" under Settings → Actions → General → Workflow
permissions, so the workflow can open the release pull request with
`GITHUB_TOKEN`.

## Security

See [SECURITY.md](SECURITY.md) for how to report a vulnerability
privately. Private vulnerability reporting is a repository setting the
maintainers enable once; until then `SECURITY.md` names the fallback.

## License

[MIT](LICENSE)

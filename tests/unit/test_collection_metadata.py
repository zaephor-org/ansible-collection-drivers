"""Metadata invariants that neither ansible-galaxy nor ansible-test checks."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
NAMESPACE = "zaephor"
NAME = "drivers"
REPOSITORY = "https://github.com/zaephor-org/ansible-collection-drivers"
# Development-only trees that must never ship in the built artifact; the
# build_ignore list in galaxy.yml is what keeps them out.
DEV_ONLY = (".github", "docs", "molecule", "tests")
# The pre-commit repository hosting each pip-pinned lint tool; a hook's `rev`
# is the tool version with a `v` prefix.
PRE_COMMIT_REPOS = {
    "yamllint": "adrienverge/yamllint",
    "ruff": "astral-sh/ruff-pre-commit",
    "ansible-lint": "ansible/ansible-lint",
}
# actionlint ships no wheel: its release is pinned by the pre-commit revision
# and by the version the CI lint job downloads.
ACTIONLINT_REPO = "rhysd/actionlint"
WORKFLOW = ".github/workflows/ci.yml"


def load(path: str) -> dict:
    return yaml.safe_load((REPO_ROOT / path).read_text(encoding="utf-8"))


def read_requirements() -> dict[str, str]:
    """Return the `name==version` pins of requirements.txt, comments dropped."""
    pins = {}
    for line in (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        pin = line.partition("#")[0].strip()
        if pin:
            name, separator, version = pin.partition("==")
            pins[name] = version
    return pins


def pre_commit_repos() -> dict[str, dict]:
    """Map each pre-commit repository, as `owner/name`, to its config block."""
    repos = load(".pre-commit-config.yaml")["repos"]
    return {repo["repo"].removeprefix("https://github.com/"): repo for repo in repos}


def workflow_env(workflow: dict, name: str) -> set[str]:
    """Return every value `name` takes in any step's `env` of a workflow."""
    return {
        str(step["env"][name])
        for job in workflow["jobs"].values()
        for step in job.get("steps", [])
        if name in step.get("env", {})
    }


def test_identity_is_pinned() -> None:
    galaxy = load("galaxy.yml")
    assert galaxy["namespace"] == NAMESPACE
    assert galaxy["name"] == NAME
    # A release bumps the version, so only its SemVer shape is pinned here;
    # the CI install-smoke job checks the built artifact against whatever
    # galaxy.yml declares.
    assert re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?", str(galaxy["version"]))


def test_license_matches_license_file() -> None:
    galaxy = load("galaxy.yml")
    assert galaxy["license"] == ["MIT"]
    assert (REPO_ROOT / galaxy["license_file"]).read_text(encoding="utf-8").startswith("MIT License")


def test_links_point_at_this_repository() -> None:
    galaxy = load("galaxy.yml")
    assert galaxy["repository"] == REPOSITORY
    assert galaxy["homepage"] == REPOSITORY
    assert galaxy["issues"] == f"{REPOSITORY}/issues"


def test_build_ignore_keeps_development_trees() -> None:
    galaxy = load("galaxy.yml")
    ignored = set(galaxy["build_ignore"])
    missing = sorted(set(DEV_ONLY) - ignored)
    assert not missing, f"build_ignore does not exclude development trees: {missing}"


def test_dependencies_are_declared_and_empty() -> None:
    galaxy = load("galaxy.yml")
    assert galaxy["dependencies"] == {}


def test_runtime_declares_a_floor_ansible_core() -> None:
    """The floor must be a `>=` range over a concrete version.

    ansible-lint skips its range check (see the skip_list in .ansible-lint)
    and ansible-test sanity's runtime-metadata test accepts any string, so
    this is the only check on the shape of the value.
    """
    requires = load("meta/runtime.yml")["requires_ansible"]
    assert isinstance(requires, str) and re.fullmatch(r">=\d+\.\d+\.\d+", requires), requires


def test_readme_declares_the_runtime_floor() -> None:
    """The README's Requirements section must match meta/runtime.yml."""
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    requires = load("meta/runtime.yml")["requires_ansible"]
    assert str(requires) in readme


def test_pre_commit_hooks_pin_the_requirements_versions() -> None:
    """Each hook revision must be the requirements.txt pin of its tool.

    dependabot bumps requirements.txt only, so the hook revisions are
    updated by hand to match; drift fails here.
    """
    requirements = read_requirements()
    repos = pre_commit_repos()
    for tool, repository in PRE_COMMIT_REPOS.items():
        assert repos[repository]["rev"] == f"v{requirements[tool]}", (
            f"the {tool} hook revision differs from requirements.txt"
        )
    # The ansible-lint hook overrides upstream's floating ansible-core.
    (hook,) = repos[PRE_COMMIT_REPOS["ansible-lint"]]["hooks"]
    assert hook["additional_dependencies"] == [f"ansible-core=={requirements['ansible-core']}"]


def test_actionlint_is_pinned_once() -> None:
    """The pre-commit revision and the release CI downloads must be the same version."""
    repo = pre_commit_repos()[ACTIONLINT_REPO]
    (hook,) = repo["hooks"]
    assert hook["id"] == "actionlint"
    downloaded = workflow_env(load(WORKFLOW), "ACTIONLINT_VERSION")
    assert downloaded == {repo["rev"].removeprefix("v")}, (
        "the ACTIONLINT_VERSION the CI lint job downloads differs from the "
        f"{ACTIONLINT_REPO} revision in .pre-commit-config.yaml"
    )


def test_changelog_fragments_use_declared_sections() -> None:
    """Every fragment section must be declared in changelogs/config.yaml."""
    config = load("changelogs/config.yaml")
    declared = {section[0] for section in config["sections"]}
    # The prelude and trivial sections are usable without being listed in
    # `sections`: antsibull-changelog reserves them by name.
    declared.add(config.get("prelude_section_name") or "")
    declared.add(config.get("trivial_section_name") or "")
    # A release with keep_fragments: false empties fragments/, so zero
    # fragments is a valid state; the loop below then has nothing to do.
    fragments = sorted((REPO_ROOT / "changelogs" / "fragments").glob("*.y*ml"))
    for fragment in fragments:
        used = set(yaml.safe_load(fragment.read_text(encoding="utf-8")) or {})
        undeclared = used - declared
        assert not undeclared, f"{fragment.name} uses undeclared sections: {sorted(undeclared)}"

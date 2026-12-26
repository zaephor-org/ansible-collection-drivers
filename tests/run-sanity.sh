#!/usr/bin/env bash
# Run ansible-test sanity against a staged copy of the collection.
#
# ansible-test only runs inside an ansible_collections/<namespace>/<name>
# layout, so this script copies the working tree (minus development-only
# paths) into a scratch tree and runs sanity there, which also makes it test
# every file instead of only the changed ones. Usage:
#
#   tests/run-sanity.sh [extra ansible-test sanity options]
#
# Requires ansible-core on PATH.
set -euo pipefail

cd "$(dirname "$0")/.."

if ! command -v ansible-test >/dev/null 2>&1; then
    echo "error: ansible-test is not on PATH; install ansible-core first" >&2
    exit 1
fi

scratch="$(mktemp -d)"
# ansible-test leaves a virtualenv cache under the staged copy, in read-only
# directories that rm alone cannot remove.
trap 'chmod -R u+w "$scratch" && rm -rf "$scratch"' EXIT

stage="$scratch/ansible_collections/zaephor/drivers"
mkdir -p "$(dirname "$stage")"
cp -a . "$stage/"
# Development-only paths: the trees galaxy.yml's build_ignore keeps out of the
# artifact, tool caches (ansible-lint's .ansible/; a local bin/ holding an
# actionlint binary, which breaks the compile test), Python bytecode, and
# ansible-test's own output.
rm -rf "${stage:?}/.ansible" "${stage:?}/.git" "${stage:?}/.github" "${stage:?}/.nox" \
    "${stage:?}/.venv" "${stage:?}/.pytest_cache" "${stage:?}/.ruff_cache" \
    "${stage:?}/bin" "${stage:?}/dist" "${stage:?}/molecule/default/.molecule" "${stage:?}/tests/output"
find "$stage" -type d -name __pycache__ -prune -exec rm -rf {} +

cd "$stage"
# No exec: the EXIT trap above must run once ansible-test is done.
ansible-test sanity --python "$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')" "$@"

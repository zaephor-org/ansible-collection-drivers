"""Integration harness: every playbook applies twice, and the second application changes nothing.

Playbooks live directly under ``targets/``. Each runs against the hosts
parsed from the inventory in ``hosts`` (or the inventory a runner names in
``DRIVERS_INVENTORY``, a file or a directory), applied once, then applied
again; the second recap must report zero changed tasks.

Against the committed inventory the suite skips with a printed reason while
it declares no real host — no hosts at all, or only the reserved
``example.com`` placeholders — so it never passes on nothing. An inventory
named in ``DRIVERS_INVENTORY`` never skips: one that is missing, unparseable,
or without a real host fails the run, as does a configured host that cannot
be reached.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
# A runner with real endpoints points DRIVERS_INVENTORY at its own inventory
# (a file or a directory), so that no real host has to be committed.
CONFIGURED_INVENTORY = os.environ.get("DRIVERS_INVENTORY")
INVENTORY = Path(CONFIGURED_INVENTORY) if CONFIGURED_INVENTORY is not None else HERE / "hosts"
PLAYBOOKS = sorted((HERE / "targets").glob("*.y*ml"))
# Reserved placeholder names mark an inventory with no real endpoint.
PLACEHOLDER = "example.com"
ENV = {
    **os.environ,
    # The recap is parsed below, so the default callback wins over any
    # stdout_callback set in the runner's ansible.cfg or environment.
    "ANSIBLE_STDOUT_CALLBACK": "default",
    # An inventory source that fails to parse is an error, not a warning
    # followed by a run against whatever else did parse.
    "ANSIBLE_INVENTORY_ANY_UNPARSED_IS_FAILED": "true",
}


class InventoryProblem(Exception):
    """The inventory cannot be used. Unlike a missing target, this is never a skip."""


def is_placeholder(host: str) -> bool:
    """True when a host name is one of the reserved example.com placeholders."""
    return host == PLACEHOLDER or host.endswith(f".{PLACEHOLDER}")


def parse_inventory_hosts() -> list[str]:
    """Parse the inventory with ansible-inventory and return its host names.

    The names come from the parsed inventory, never from the file's raw
    text: a comment or group name cannot hide a real host or fake one.
    """
    command = ["ansible-inventory", "-i", str(INVENTORY), "--list"]
    result = subprocess.run(command, check=False, capture_output=True, text=True, env=ENV)
    output = f"{result.stdout}{result.stderr}"
    if result.returncode != 0:
        raise InventoryProblem(f"`{' '.join(command)}` exited {result.returncode}:\n{output}")
    try:
        listing = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise InventoryProblem(
            f"`{' '.join(command)}` printed no JSON inventory ({error}):\n{output}"
        ) from error
    # Hosts live in each group's `hosts` entry (a list, or a dict keyed by
    # host name when hosts carry vars); `_meta.hostvars` stays empty for
    # hosts without vars, so it cannot be the source of host names.
    return sorted(
        host
        for name, group in listing.items()
        if not name.startswith("_") and isinstance(group, dict)
        for host in (group.get("hosts") or {})
    )


def skip_reason() -> str | None:
    """Return why the smoke cannot run against the committed inventory, or None.

    An inventory named in DRIVERS_INVENTORY never skips: every condition
    below is a failure for it, so a runner configured to test cannot go
    green without testing.
    """
    if CONFIGURED_INVENTORY == "":
        raise InventoryProblem("DRIVERS_INVENTORY is set but empty; unset it or name an inventory")
    if shutil.which("ansible-inventory") is None:
        reason = "ansible-inventory is not on PATH; install ansible-core to run the smoke"
    elif not INVENTORY.exists():
        raise InventoryProblem(f"inventory {INVENTORY} does not exist")
    else:
        hosts = parse_inventory_hosts()
        if not hosts:
            reason = f"inventory {INVENTORY} declares no hosts"
        elif all(is_placeholder(host) for host in hosts):
            reason = f"inventory {INVENTORY} lists only reserved {PLACEHOLDER} placeholders"
        else:
            return None
        reason += "; point DRIVERS_INVENTORY at a reachable inventory to run the smoke"
    if CONFIGURED_INVENTORY is not None:
        raise InventoryProblem(reason)
    return reason


PROBLEM: str | None = None
try:
    REASON = skip_reason()
except InventoryProblem as problem:
    PROBLEM = str(problem)
    REASON = "the inventory is unusable; test_inventory_is_usable reports why"


def test_inventory_is_usable() -> None:
    """A missing, unparseable or host-less configured inventory fails the run; it never skips."""
    assert PROBLEM is None, PROBLEM


def run_playbook(playbook: Path) -> str:
    """Apply a playbook against the inventory and return its standard output."""
    command = ["ansible-playbook", "-i", str(INVENTORY), str(playbook)]
    result = subprocess.run(command, check=False, capture_output=True, text=True, env=ENV)
    if result.returncode != 0:
        pytest.fail(
            f"`{' '.join(command)}` exited {result.returncode}:\n{result.stdout}{result.stderr}"
        )
    return result.stdout


def changed_tasks(output: str) -> int:
    """Count the changed tasks summed over the hosts in the PLAY RECAP block."""
    assert "PLAY RECAP" in output, f"ansible-playbook printed no PLAY RECAP:\n{output}"
    recap = output.split("PLAY RECAP", 1)[1]
    hosts = re.findall(r"ok=(\d+)", recap)
    assert hosts, f"the recap lists no hosts, so the playbook matched nothing:\n{output}"
    return sum(int(count) for count in re.findall(r"changed=(\d+)", recap))


def test_suite_has_playbooks() -> None:
    assert PLAYBOOKS, f"no integration playbooks under {HERE / 'targets'}"


@pytest.mark.skipif(REASON is not None, reason=REASON or "")
@pytest.mark.parametrize("playbook", PLAYBOOKS, ids=lambda playbook: playbook.name)
def test_playbook_is_idempotent(playbook: Path) -> None:
    run_playbook(playbook)
    second = run_playbook(playbook)
    assert changed_tasks(second) == 0, f"the second application changed tasks:\n{second}"

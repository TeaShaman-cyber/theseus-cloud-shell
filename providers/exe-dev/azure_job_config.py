#!/usr/bin/env python3
"""Read-only Azure Job metadata validation; offline synthetic regression model."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess

AZ_OWNER = Path.home() / ".local/bin/az-owner"
# Project at the provider boundary. Never ask for secret values or raw config.
QUERY = (
    "{names:properties.configuration.secrets[].name,"
    "refs:([properties.template.containers[].env[].secretRef,"
    "properties.template.initContainers[].env[].secretRef,"
    "properties.template.volumes[].secrets[].secretRef,"
    "(properties.template.volumes[?storageType == 'Secret' && !secrets]"
    " && properties.configuration.secrets[].name),"
    "properties.configuration.registries[].passwordSecretRef,"
    "properties.configuration.eventTriggerConfig.scale.rules[].auth[].secretRef][]"
    " | [?@ != `null`]),state:properties.provisioningState}"
)
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
# Deliberately conservative ASCII subset of Azure resource-name rules.
GROUP = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.()-]{0,89}")
JOB = re.compile(r"[a-z][a-z0-9-]{0,31}")


def nameset(items):
    if not isinstance(items, list) or any(
        not isinstance(item, str) or not NAME.fullmatch(item) for item in items
    ):
        raise ValueError("invalid name metadata")
    return set(items)


def inventory(raw, expected_names, expected_refs):
    """Allowlist the output; absence is not evidence of an empty inventory."""
    try:
        names = nameset(raw["names"])
        refs = nameset(raw["refs"])
        wanted_names = nameset(expected_names)
        wanted_refs = nameset(expected_refs)
        state = raw["state"]
        if state not in ("Succeeded", "Failed", "Canceled", "Updating",
                         "Creating", "Deleting"):
            raise ValueError("unknown provisioning state")
    except (KeyError, TypeError, ValueError):
        return {"status": "FAILED", "reason": "INVALID_METADATA"}
    missing_names = wanted_names - names
    missing_refs = wanted_refs - refs
    dangling = refs - names
    verified = not (missing_names or missing_refs or dangling) and state == "Succeeded"
    return {"status": "VERIFIED" if verified else "FAILED",
            "names": sorted(names), "refs": sorted(refs), "state": state,
            "missing_names": sorted(missing_names), "missing_refs": sorted(missing_refs),
            "dangling_refs": sorted(dangling)}


def read_job(group, name, expected_names, expected_refs):
    """Single fixed read-only command; provider diagnostics never pass through."""
    if not isinstance(group, str) or not GROUP.fullmatch(group) or group.endswith("."):
        return {"status": "FAILED", "reason": "INVALID_TARGET"}
    if not isinstance(name, str) or not JOB.fullmatch(name) or name.endswith("-") or "--" in name:
        return {"status": "FAILED", "reason": "INVALID_TARGET"}
    try:
        proc = subprocess.run(
            [str(AZ_OWNER), "containerapp", "job", "show",
             "--resource-group=" + group, "--name=" + name,
             "--query", QUERY, "--output", "json", "--only-show-errors"],
            # az-owner owns temporary credential cleanup; never hard-kill it
            # with subprocess.run's timeout.
            capture_output=True, text=True, check=False,
        )
        if proc.returncode:
            return {"status": "FAILED", "reason": "PROVIDER_READ_FAILED"}
        return inventory(json.loads(proc.stdout), expected_names, expected_refs)
    except (OSError, subprocess.SubprocessError, ValueError):
        return {"status": "FAILED", "reason": "PROVIDER_READ_FAILED"}


class SyntheticJob:
    """In-memory collection-replacement model; not a cloud provider adapter."""

    def __init__(self, entries, refs, fail=False):
        self.entries = dict(entries)
        self.refs = list(refs)
        self.fail = fail
        self.writes = 0

    def snapshot(self):
        return dict(self.entries)

    def metadata(self):
        return {"names": list(self.entries), "refs": list(self.refs),
                "state": "Succeeded"}

    def replace(self, entries):
        self.writes += 1
        if self.fail:
            raise RuntimeError("synthetic failure")
        self.entries = dict(entries)


def exact_inventory(receipt, entries, refs):
    return (receipt["status"] == "VERIFIED"
            and set(receipt["names"]) == set(entries)
            and set(receipt["refs"]) == set(refs))


def exercise(fake, desired):
    """Offline only: test preservation, no-op, failures, independent readback."""
    if not isinstance(fake, SyntheticJob):
        raise TypeError("synthetic adapter required")
    before = fake.snapshot()
    if any(not isinstance(value, str) or not value.startswith("fixture-")
           for value in [*before.values(), *desired.values()]):
        raise ValueError("synthetic fixtures required")
    nameset(list(before))
    nameset(list(desired))
    refs = list(fake.refs)
    target = {**before, **desired}
    states = ["PLANNED"]
    baseline = inventory(fake.metadata(), list(before), refs)
    if not exact_inventory(baseline, before, refs):
        return {"states": [*states, "FAILED"], "reason": "INVALID_BASELINE",
                "readback": baseline}
    if target != before:
        try:
            fake.replace(target)
        except RuntimeError:
            # No retries. Read back metadata without trusting the failed write.
            observed = inventory(fake.metadata(), list(before), refs)
            return {"states": [*states, "FAILED"], "reason": "SYNTHETIC_WRITE_FAILED",
                    "readback": observed,
                    "synthetic_unchanged": (exact_inventory(observed, before, refs)
                                            and fake.snapshot() == before)}
        states.append("EXECUTED")
    observed = inventory(fake.metadata(), list(target), refs)
    verified = exact_inventory(observed, target, refs) and fake.snapshot() == target
    return {"states": [*states, "VERIFIED" if verified else "FAILED"],
            "readback": observed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resource-group", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--expect-name", action="append", default=[])
    parser.add_argument("--expect-ref", action="append", default=[])
    args = parser.parse_args()
    result = read_job(args.resource_group, args.name, args.expect_name, args.expect_ref)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "VERIFIED" else 1


if __name__ == "__main__":
    raise SystemExit(main())

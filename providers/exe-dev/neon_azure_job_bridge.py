#!/usr/bin/env python3
"""Bounded Neon connection-string enrollment into an existing Azure Container Apps Job."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from azure_job_config import read_job

# Use the managed Node 22 launcher; the underlying CLI requires Node >=20.19.
NEON = Path("/usr/local/bin/neon")
AZ_OWNER = Path.home() / ".local/bin/az-owner"
NEON_PROFILE = "theseus-monitoring-admin"

PROJECT_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,59}")
BRANCH = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}")
PG_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_$-]{0,62}")
GROUP = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.()-]{0,89}")
JOB = re.compile(r"[a-z][a-z0-9-]{0,31}")
AZ_SECRET = re.compile(r"[a-z0-9][a-z0-9-]{0,19}")
MAX_URI_CHARS = 8192


class BridgeError(RuntimeError):
    pass


class Config:
    def __init__(
        self, project_id, branch, role_name, database_name, pooled,
        resource_group, job_name, secret_name,
    ):
        self.project_id = project_id
        self.branch = branch
        self.role_name = role_name
        self.database_name = database_name
        self.pooled = pooled
        self.resource_group = resource_group
        self.job_name = job_name
        self.secret_name = secret_name


def _valid(cfg: Config) -> bool:
    return bool(
        PROJECT_ID.fullmatch(cfg.project_id)
        and BRANCH.fullmatch(cfg.branch)
        and PG_IDENT.fullmatch(cfg.role_name)
        and PG_IDENT.fullmatch(cfg.database_name)
        and GROUP.fullmatch(cfg.resource_group)
        and not cfg.resource_group.endswith(".")
        and JOB.fullmatch(cfg.job_name)
        and not cfg.job_name.endswith("-")
        and "--" not in cfg.job_name
        and AZ_SECRET.fullmatch(cfg.secret_name)
    )


def _connection_string(value: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > MAX_URI_CHARS
        or any(c in value for c in ("\n", "\r", "\x00"))
        or any(ord(c) < 0x20 for c in value)
    ):
        raise BridgeError("INVALID_NEON_OUTPUT")
    try:
        parsed = urlsplit(value)
    except ValueError:
        raise BridgeError("INVALID_NEON_OUTPUT") from None
    if parsed.scheme not in {"postgres", "postgresql"} or not parsed.netloc or not parsed.path:
        raise BridgeError("INVALID_NEON_OUTPUT")
    return value


def read_neon_connection_string(cfg: Config) -> str:
    if not _valid(cfg):
        raise BridgeError("INVALID_INPUT")
    argv = [
        str(NEON), "--profile", NEON_PROFILE,
        "connection-string", cfg.branch,
        "--project-id", cfg.project_id,
        "--role-name", cfg.role_name,
        "--database-name", cfg.database_name,
        "--output", "json", "--no-color",
    ]
    if cfg.pooled:
        argv.append("--pooled")
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, check=False)
    except (OSError, subprocess.SubprocessError):
        raise BridgeError("NEON_READ_FAILED") from None
    if proc.returncode:
        raise BridgeError("NEON_READ_FAILED")
    return _connection_string(proc.stdout.strip())


def write_azure_job_secret(cfg: Config, secret_value: str) -> None:
    if not _valid(cfg):
        raise BridgeError("INVALID_INPUT")
    _connection_string(secret_value)
    argv = [
        str(AZ_OWNER), "job-secret-set-stdin",
        "--resource-group", cfg.resource_group,
        "--name", cfg.job_name,
        "--secret-name", cfg.secret_name,
    ]
    try:
        proc = subprocess.run(
            argv,
            input=secret_value,
            text=True,
            capture_output=True,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        raise BridgeError("AZURE_WRITE_FAILED") from None
    if proc.returncode:
        raise BridgeError("AZURE_WRITE_FAILED")


def _same_after(before: dict, after: dict, secret_name: str) -> bool:
    if before.get("status") != "VERIFIED" or after.get("status") != "VERIFIED":
        return False
    return (
        set(after.get("names", [])) == set(before.get("names", [])) | {secret_name}
        and set(after.get("refs", [])) == set(before.get("refs", []))
        and after.get("state") == "Succeeded"
    )


def enroll(cfg: Config) -> dict:
    if not _valid(cfg):
        return {"states": ["PLANNED", "FAILED"], "reason": "INVALID_INPUT"}

    before = read_job(cfg.resource_group, cfg.job_name, [], [])
    if before.get("status") != "VERIFIED":
        return {"states": ["PLANNED", "FAILED"], "reason": "INVALID_BASELINE"}

    value = read_neon_connection_string(cfg)
    try:
        write_azure_job_secret(cfg, value)
    except BridgeError:
        after_failure = read_job(cfg.resource_group, cfg.job_name, [], [])
        unchanged = (
            after_failure.get("status") == "VERIFIED"
            and set(after_failure.get("names", [])) == set(before.get("names", []))
            and set(after_failure.get("refs", [])) == set(before.get("refs", []))
            and after_failure.get("state") == before.get("state")
        )
        return {
            "states": ["PLANNED", "FAILED" if unchanged else "AMBIGUOUS"],
            "reason": "AZURE_WRITE_FAILED",
            "secret_name": cfg.secret_name,
        }
    finally:
        value = ""

    after = read_job(cfg.resource_group, cfg.job_name, [cfg.secret_name], [])
    if not _same_after(before, after, cfg.secret_name):
        return {
            "states": ["PLANNED", "ENROLLED", "AMBIGUOUS"],
            "reason": "POSTCONDITION_MISMATCH",
            "secret_name": cfg.secret_name,
        }
    return {
        "states": ["PLANNED", "ENROLLED", "VERIFIED_METADATA"],
        "secret_name": cfg.secret_name,
    }


def plan(cfg: Config) -> dict:
    """Independent read-only preflight; never fetch secret values."""
    if not _valid(cfg):
        return {"states": ["PLANNED", "FAILED"], "reason": "INVALID_INPUT"}
    baseline = read_job(cfg.resource_group, cfg.job_name, [], [])
    if baseline.get("status") != "VERIFIED":
        return {"states": ["PLANNED", "FAILED"], "reason": "INVALID_BASELINE"}
    return {
        "states": ["PLANNED"],
        "secret_name": cfg.secret_name,
        "secret_present": cfg.secret_name in baseline["names"],
        "name_count": len(baseline["names"]),
        "reference_count": len(baseline["refs"]),
        "state": baseline["state"],
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project-id", required=True)
    p.add_argument("--branch", required=True)
    p.add_argument("--role-name", required=True)
    p.add_argument("--database-name", required=True)
    p.add_argument("--pooled", action="store_true")
    p.add_argument("--resource-group", required=True)
    p.add_argument("--job-name", required=True)
    p.add_argument("--secret-name", required=True)
    p.add_argument("--apply", action="store_true")
    a = p.parse_args()
    cfg = Config(
        a.project_id, a.branch, a.role_name, a.database_name, a.pooled,
        a.resource_group, a.job_name, a.secret_name,
    )
    if not a.apply:
        receipt = plan(cfg)
    else:
        try:
            receipt = enroll(cfg)
        except BridgeError as exc:
            receipt = {"states": ["PLANNED", "FAILED"], "reason": str(exc)}
    print(json.dumps(receipt, sort_keys=True))
    return 0 if receipt["states"][-1] in {"PLANNED", "VERIFIED_METADATA"} else 1


if __name__ == "__main__":
    raise SystemExit(main())

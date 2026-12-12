"""Scoped Session Search index-source bearer pairing, with no token in argv/logs."""
from __future__ import annotations

import argparse
import json
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

NEON_API = "https://neon.int.exe.xyz/api/v2"
AZ_OWNER = "/home/exedev/.local/bin/az-owner"
TOKEN_ENV = "SESSION_SEARCH_INDEX_SOURCE_TOKEN"
AZ_SECRET = "index-source-token"
AZ_ENV_REF = "secretref:index-source-token"
ID = re.compile(r"[a-z0-9][a-z0-9-]{0,59}")
FUNCTION = re.compile(r"[a-z0-9]{1,20}")
GROUP = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9_.()-]{0,89}")
JOB = re.compile(r"[a-z][a-z0-9-]{0,31}")


class PairError(RuntimeError):
    """Fixed, redacted error code; no provider payload or credential text."""


@dataclass(frozen=True)
class Config:
    project_id: str
    branch_id: str
    function: str
    group: str
    job: str


def validate(cfg: Config) -> None:
    if not (ID.fullmatch(cfg.project_id) and ID.fullmatch(cfg.branch_id)
            and FUNCTION.fullmatch(cfg.function) and GROUP.fullmatch(cfg.group)
            and JOB.fullmatch(cfg.job) and not cfg.job.endswith("-")
            and "--" not in cfg.job):
        raise PairError("INVALID_TARGET")


def _url(cfg: Config) -> str:
    return (f"{NEON_API}/projects/{cfg.project_id}/branches/"
            f"{cfg.branch_id}/functions/{cfg.function}")


def get_function(cfg: Config) -> dict:
    try:
        with urllib.request.urlopen(_url(cfg), timeout=20) as res:
            data = json.load(res)["function"]
        deployment = data["active_deployment"]
        names = deployment["environment"]
        address = data["invocation_url"]
        url = urllib.parse.urlsplit(address)
        if (url.scheme != "https" or not url.hostname
                or not url.hostname.endswith(".neon.tech")
                or url.username or url.password or url.port
                or url.query or url.fragment):
            raise ValueError()
        if not (isinstance(names, list) and all(isinstance(n, str) for n in names)
                and isinstance(deployment["id"], (str, int))):
            raise ValueError()
        return {"active_id": deployment["id"], "names": set(names), "url": address}
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
        raise PairError("NEON_READ_FAILED") from None


def get_azure_job(cfg: Config) -> dict:
    cmd = [AZ_OWNER, "containerapp", "job", "show",
           "-g", cfg.group, "-n", cfg.job, "-o", "json", "--only-show-errors"]
    try:
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             check=False, timeout=90)
        if res.returncode:
            raise ValueError()
        data = json.loads(res.stdout)
        job = data["properties"]
        containers = job["template"]["containers"]
        if len(containers) != 1 or job["provisioningState"] != "Succeeded":
            raise ValueError()
        return {
            "names": {s["name"] for s in job["configuration"]["secrets"]},
            "refs": {e["secretRef"] for e in containers[0]["env"] if e.get("secretRef")},
            "env_names": {e["name"] for e in containers[0]["env"]},
            "trigger": job["configuration"]["triggerType"],
        }
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        raise PairError("AZURE_READ_FAILED") from None


def write_azure_secret(cfg: Config, token: str) -> None:
    args = [AZ_OWNER, "job-secret-set-stdin", "--resource-group", cfg.group,
            "--name", cfg.job, "--secret-name", AZ_SECRET]
    try:
        result = subprocess.run(args, input=token.encode("ascii"),
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                check=False, timeout=160)
        if result.returncode:
            raise ValueError()
    except (OSError, subprocess.SubprocessError, ValueError):
        raise PairError("AZURE_WRITE_FAILED") from None


def _multipart_environment(token: str) -> tuple[str, bytes]:
    """Minimal multipart part; request body is private process memory only."""
    boundary = "theseus-" + secrets.token_hex(12)
    value = json.dumps({TOKEN_ENV: token}, separators=(",", ":"), ensure_ascii=True)
    data = (f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="environment"\r\n'
            "Content-Type: application/json\r\n\r\n"
            f"{value}\r\n--{boundary}--\r\n").encode("ascii")
    return f"multipart/form-data; boundary={boundary}", data


def deploy_neon(cfg: Config, token: str) -> None:
    content_type, payload = _multipart_environment(token)
    request = urllib.request.Request(
        _url(cfg) + "/deployments", data=payload, method="POST",
        headers={"Content-Type": content_type, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=100) as response:
            if response.status not in (200, 201, 202):
                raise ValueError()
            response.read(256 * 1024)  # discard potential provider metadata
    except (OSError, ValueError):
        raise PairError("NEON_DEPLOY_FAILED") from None


def probe_source(cfg: Config, token: str) -> None:
    state = get_function(cfg)
    url = urllib.parse.urljoin(state["url"].rstrip("/") + "/", "index-source")
    # Empty JSON is invalid *after* authorization: 401 absent token, 400 accepted.
    req = urllib.request.Request(url, data=b"{}", method="POST",
                                 headers={"Authorization": "Bearer " + token,
                                          "Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=18).close()
    except urllib.error.HTTPError as error:
        if error.code == 400:
            error.close()
            return
        error.close()
    except OSError:
        pass
    raise PairError("SOURCE_AUTH_UNVERIFIED")


def set_azure_ref(cfg: Config) -> None:
    args = [AZ_OWNER, "containerapp", "job", "update", "-g", cfg.group, "-n", cfg.job,
            "--set-env-vars", TOKEN_ENV + "=" + AZ_ENV_REF,
            "--only-show-errors", "-o", "none"]
    try:
        res = subprocess.run(args, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, check=False, timeout=120)
        if res.returncode:
            raise ValueError()
    except (OSError, subprocess.SubprocessError, ValueError):
        raise PairError("AZURE_REF_FAILED") from None


def _readback_function(cfg: Config, prior: dict) -> bool:
    # Bounded reads, no repeated mutation on unknown deployment state.
    for _ in range(8):
        result = get_function(cfg)
        if (result["active_id"] != prior["active_id"]
                and prior["names"] <= result["names"]
                and TOKEN_ENV in result["names"]):
            return True
        time.sleep(3)
    return False


def pair(cfg: Config) -> dict:
    validate(cfg)
    previous = get_function(cfg)
    before = get_azure_job(cfg)
    if (before["trigger"] != "Manual" or AZ_SECRET in before["names"]
            or TOKEN_ENV in before.get("env_names", set())):
        return {"states": ["PLANNED", "FAILED"], "reason": "UNEXPECTED_AZURE_STATE"}

    token = secrets.token_urlsafe(48)
    try:
        try:
            write_azure_secret(cfg, token)
        except PairError as error:
            return {"states": ["PLANNED", "FAILED"], "reason": str(error)}
        try:
            deploy_neon(cfg, token)
        except PairError as error:
            return {"states": ["PLANNED", "AZURE_ENROLLED", "AMBIGUOUS"],
                    "reason": str(error)}
        try:
            neon_verified = _readback_function(cfg, previous)
        except PairError:
            neon_verified = False
        if not neon_verified:
            return {"states": ["PLANNED", "AZURE_ENROLLED", "NEON_DEPLOYED", "AMBIGUOUS"],
                    "reason": "NEON_DEPLOY_UNVERIFIED"}
        try:
            probe_source(cfg, token)
        except PairError:
            return {"states": ["PLANNED", "AZURE_ENROLLED", "NEON_DEPLOYED", "AMBIGUOUS"],
                    "reason": "SOURCE_AUTH_UNVERIFIED"}
        try:
            set_azure_ref(cfg)
            after = get_azure_job(cfg)
        except PairError as error:
            return {"states": ["PLANNED", "AZURE_ENROLLED", "NEON_DEPLOYED", "AMBIGUOUS"],
                    "reason": str(error)}
        if not (after["trigger"] == "Manual"
                and after["names"] == before["names"] | {AZ_SECRET}
                and after["refs"] == before["refs"] | {AZ_SECRET}
                and TOKEN_ENV in after["env_names"]):
            return {"states": ["PLANNED", "AZURE_ENROLLED", "NEON_DEPLOYED", "AMBIGUOUS"],
                    "reason": "POSTCONDITION_MISMATCH"}
        return {"states": ["PLANNED", "AZURE_ENROLLED",
                           "NEON_DEPLOYED", "VERIFIED_PAIR"]}
    finally:
        token = ""


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("project-id", "branch-id", "function", "group", "job"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--apply", action="store_true")
    args = p.parse_args()
    cfg = Config(args.project_id, args.branch_id, args.function, args.group, args.job)
    try:
        validate(cfg)
        if args.apply:
            receipt = pair(cfg)
        else:
            fn, azure = get_function(cfg), get_azure_job(cfg)
            receipt = {"states": ["PLANNED"], "function_deployment": fn["active_id"],
                       "source_token_name_present": TOKEN_ENV in fn["names"],
                       "azure_token_present": AZ_SECRET in azure["names"],
                       "azure_trigger": azure["trigger"]}
    except PairError as error:
        receipt = {"states": ["FAILED"], "reason": str(error)}
    print(json.dumps(receipt, sort_keys=True))
    return 0 if receipt["states"][-1] in ("PLANNED", "VERIFIED_PAIR") else 1


if __name__ == "__main__":
    sys.exit(main())

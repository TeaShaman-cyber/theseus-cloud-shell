#!/usr/bin/env python3
"""Read-only Layerbase operator check. Never expose raw provider responses."""
import json
import subprocess
import sys


def read_json(url):
    result = subprocess.run(
        ["/usr/bin/curl", "-q", "--fail", "--silent", "--max-time", "12",
         "--max-filesize", "1048576", url],
        capture_output=True, check=True, timeout=15,
    )
    return json.loads(result.stdout)


def check(read=read_json):
    attachment = read("https://reflection.int.exe.xyz/integrations")
    if not any(item.get("name") == "layerbase" for item in attachment["integrations"]):
        raise ValueError("Layerbase not attached")
    identity = read("https://layerbase.int.exe.xyz/v1/me")
    user = identity["user"]
    if not isinstance(user.get("id"), str) or not user["id"]:
        raise ValueError("missing authenticated identity")
    plan = user.get("plan")
    if plan not in ("free", "solo", "pro"):
        raise ValueError("unknown plan")
    quota = identity["usage"].get("programmaticCreates")
    if not isinstance(quota, dict) or any(
        type(quota.get(key)) is not int or quota[key] < 0 for key in ("used", "limit")
    ):
        raise ValueError("invalid creation quota")
    databases = read("https://layerbase.int.exe.xyz/v1/databases")["databases"]
    if not isinstance(databases, list):
        raise ValueError("invalid database inventory")
    return {"status": "VERIFIED", "attached": True, "plan": plan,
            "databases": len(databases),
            "programmatic_creates": {key: quota[key] for key in ("used", "limit")}}


if __name__ == "__main__":
    try:
        if len(sys.argv) != 1:
            raise ValueError("no arguments accepted")
        print(json.dumps(check(), sort_keys=True))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError):
        print(json.dumps({"status": "UNAVAILABLE", "reason": "attachment, API or response validation failed"}))
        sys.exit(1)

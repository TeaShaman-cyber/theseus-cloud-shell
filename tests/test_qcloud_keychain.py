"""Native keychain mode must override plaintext fallback requests."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

LAUNCHER = Path(__file__).resolve().parents[1] / "providers/exe-dev/qcloud-keychain"


class QcloudKeychainTest(unittest.TestCase):
    def test_native_cli_receives_required_keychain_mode_and_arguments(self):
        with tempfile.TemporaryDirectory() as home:
            cli = Path(home)/".local/opt/qcloud-0.37.0/qcloud"
            cli.parent.mkdir(parents=True)
            cli.write_text('#!/bin/sh\nprintf "%s\\n" "$QDRANT_CLOUD_TOKEN_STORE" "$@"\nexit 17\n')
            cli.chmod(0o700)
            r = subprocess.run([str(LAUNCHER), "cluster", "list", "--json"],
                               env=dict(os.environ, HOME=home, QDRANT_CLOUD_TOKEN_STORE="file"),
                               capture_output=True, text=True, timeout=5)
            self.assertEqual(r.returncode,17)
            self.assertEqual(r.stdout.splitlines(),["keychain","cluster","list","--json"])

    def test_inherited_credential_and_endpoint_overrides_are_removed(self):
        names = ("API_KEY", "ACCOUNT_ID", "CONTEXT", "ENDPOINT", "CONFIG",
                 "OAUTH_CLIENT_ID", "CONSOLE_URL", "DEBUG")
        with tempfile.TemporaryDirectory() as home:
            cli = Path(home)/".local/opt/qcloud-0.37.0/qcloud"
            cli.parent.mkdir(parents=True)
            cli.write_text('#!/bin/sh\nenv | cut -d= -f1 | grep "^QDRANT_CLOUD_" | sort\n')
            cli.chmod(0o700)
            env = dict(os.environ, HOME=home)
            env.update({"QDRANT_CLOUD_"+name:"synthetic-override" for name in names})
            r = subprocess.run([str(LAUNCHER), "auth", "status"], env=env,
                               capture_output=True, text=True, timeout=5)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(r.stdout.splitlines(),["QDRANT_CLOUD_TOKEN_STORE"])

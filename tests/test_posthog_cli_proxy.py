"""Offline regression for the pinned proxy-backed PostHog launcher."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

WRAPPER = Path(__file__).resolve().parents[1] / "providers/exe-dev/posthog-cli-proxy"


class PostHogProxyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        home = Path(self.temp.name)
        cli = home / ".local/opt/posthog-cli-0.20.2/node_modules/.bin/posthog-cli"
        cli.parent.mkdir(parents=True)
        cli.write_text(
            "#!/usr/bin/python3\nimport json,os,sys\n"
            "print(json.dumps({'args':sys.argv[1:],'env':dict(os.environ)}))\n"
        )
        cli.chmod(0o700)
        self.env = {**os.environ, "HOME": str(home),
                    "POSTHOG_CLI_API_KEY": "synthetic-secret",
                    "POSTHOG_CLI_HOST": "https://wrong.invalid",
                    "POSTHOG_PROJECT_ID": "999"}

    def invoke(self, *args):
        return subprocess.run(
            ["/bin/bash", str(WRAPPER), *args], env=self.env,
            capture_output=True, text=True, check=False,
        )

    def test_pinned_target_without_inherited_credentials(self):
        result = self.invoke("api", "call", "scout-config-list", "{}")
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = json.loads(result.stdout)
        self.assertEqual(receipt["args"], ["api", "call", "scout-config-list", "{}"])
        env = receipt["env"]
        self.assertEqual(env["POSTHOG_CLI_HOST"], "https://posthog.int.exe.xyz")
        self.assertEqual(env["POSTHOG_CLI_PROJECT_ID"], "649512")
        self.assertEqual(env["POSTHOG_CLI_API_KEY"], "provider-injected-placeholder")
        self.assertNotIn("POSTHOG_PROJECT_ID", env)
        self.assertNotIn("synthetic-secret", result.stdout)

    def test_reject_auth_and_target_overrides(self):
        for args in [
            ("login",), ("update",), ("--host", "https://wrong.invalid", "api"),
            ("api", "call", "--project-id=999", "scout-config-list", "{}"),
            ("api", "--dotenv-file", "file"),
        ]:
            with self.subTest(args=args):
                result = self.invoke(*args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")

    def test_version_available(self):
        result = self.invoke("--version")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["args"], ["--version"])

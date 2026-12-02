"""Offline wrapper contract with fake CLI and synthetic OAuth records."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

WRAPPER = Path(__file__).resolve().parents[1] / "providers/exe-dev/vercel-keyring"


class VercelKeyringTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir="/dev/shm")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.home = self.root / "home"
        self.runtime = self.root / "run"
        self.runtime.mkdir(mode=0o700)
        self.bin = self.home / ".local/bin"
        self.bin.mkdir(parents=True)
        self.record = self.root / "record.json"
        self.record.write_text('{"token":"fake-old","refreshToken":"fake-refresh"}')
        self.env = dict(os.environ, HOME=str(self.home), XDG_RUNTIME_DIR=str(self.runtime),
                        TEST_RECORD=str(self.record))
        self.script(self.bin / "secret-tool", """#!/bin/bash
case "$1" in
lookup) cat "$TEST_RECORD";;
store) cat > "$TEST_RECORD";;
*) exit 9;;
esac
""")
        cli = self.home / ".local/opt/vercel-68.0.0/node_modules/.bin/vercel"
        cli.parent.mkdir(parents=True)
        self.script(cli, """#!/bin/bash
test "$1" = --global-config || exit 8
case "$3" in
whoami) echo synthetic;;
rotate) printf '{"token":"fake-new","refreshToken":"fake-rotated"}' > "$2/auth.json"; exit 17;;
*) exit 9;;
esac
""")

    def script(self, path, body):
        path.write_text(body)
        path.chmod(0o700)

    def invoke(self, *args):
        return subprocess.run([str(WRAPPER), *args], env=self.env,
                              capture_output=True, text=True, timeout=10)

    def test_read_only_and_cleanup(self):
        r = self.invoke("whoami")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "synthetic")
        self.assertEqual(list(self.runtime.glob("theseus-vercel-cli.*")), [])

    def test_rotation_survives_failed_command(self):
        r = self.invoke("rotate")
        self.assertEqual(r.returncode, 17, r.stderr)
        self.assertEqual(json.loads(self.record.read_text())["refreshToken"], "fake-rotated")
        self.assertEqual(list(self.runtime.glob("theseus-vercel-cli.*")), [])

    def test_rejects_auth_override(self):
        r = self.invoke("--global-config", "/tmp/elsewhere", "whoami")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(list(self.runtime.glob("theseus-vercel-cli.*")), [])

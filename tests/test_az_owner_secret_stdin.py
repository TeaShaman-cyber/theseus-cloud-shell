import importlib.machinery
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
AZ_OWNER_PATH = ROOT / "providers/exe-dev/az-owner"
az_owner = importlib.machinery.SourceFileLoader("az_owner_module", str(AZ_OWNER_PATH)).load_module()


class AzOwnerSecretStdinTests(unittest.TestCase):
    def test_inprocess_child_receives_secret_on_stdin_not_argv(self):
        secret = b"postgresql://u:fixture-private@h/db"
        with patch.object(az_owner.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, b"", b"fixture-private")
            rc = az_owner._run_job_secret_set_stdin(
                {"AZURE_CONFIG_DIR": "/run/user/1000/demo"},
                "rg-demo", "demo-job", "neon-metadata", secret,
            )
        self.assertEqual(rc, 0)
        argv = run.call_args.args[0]
        self.assertEqual(argv[0], az_owner.AZ_PYTHON)
        self.assertNotIn(secret.decode(), json.dumps(argv))
        self.assertEqual(run.call_args.kwargs["input"], secret)
        self.assertIs(run.call_args.kwargs["stdout"], subprocess.DEVNULL)

    def test_invalid_or_multiline_secret_never_spawns_azure(self):
        for secret in [b"", b"x\ny", b"x\x00y", b"x" * (az_owner.MAX_SECRET_BYTES + 1)]:
            with self.subTest(length=len(secret)), patch.object(az_owner.subprocess, "run") as run:
                rc = az_owner._run_job_secret_set_stdin(
                    {}, "rg-demo", "demo-job", "neon-metadata", secret,
                )
                self.assertEqual(rc, 2)
                run.assert_not_called()


if __name__ == "__main__":
    unittest.main()

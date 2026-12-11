import importlib.machinery
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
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
        self.assertEqual(argv[1:3], ["-I", "-c"])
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


    def test_exact_request_parser(self):
        argv = ["job-secret-set-stdin", "--resource-group", "rg-demo",
                "--name", "demo-job", "--secret-name", "neon-metadata"]
        self.assertEqual(az_owner._parse_job_secret_stdin(argv),
                         ("rg-demo", "demo-job", "neon-metadata"))
        self.assertIsNone(az_owner._parse_job_secret_stdin(["account", "show"]))
        for bad in (argv[:-1], [*argv[:-1], "BAD NAME"],
                    [*argv[:3], "--bad", *argv[4:]]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                az_owner._parse_job_secret_stdin(bad)


    def test_main_dispatches_secret_without_value_in_os_argv(self):
        value = b"postgresql://u:fixture-private@h/db"
        fake_pem = b"BEGIN PRIVATE KEY\nfixture\nBEGIN CERTIFICATE\n"
        with tempfile.TemporaryDirectory() as root, \
             patch.object(az_owner, "RUNTIME_ROOT", Path(root)), \
             patch.object(az_owner.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(value))), \
             patch.object(az_owner.subprocess, "run") as run, \
             patch.object(az_owner, "_run_job_secret_set_stdin", return_value=0) as write:
            run.side_effect = [
                subprocess.CompletedProcess([], 0, fake_pem, b""),
                subprocess.CompletedProcess([], 0, b"", b""),
            ]
            rc = az_owner.main([
                "job-secret-set-stdin", "--resource-group", "rg-demo",
                "--name", "demo-job", "--secret-name", "neon-metadata",
            ])
            self.assertEqual(rc, 0)
            self.assertEqual(run.call_count, 2)
            self.assertEqual(write.call_args.args[1:4],
                             ("rg-demo", "demo-job", "neon-metadata"))
            self.assertEqual(write.call_args.args[4], value)
            self.assertNotIn(value.decode(), json.dumps([call.args for call in run.call_args_list]))
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_invalid_request_never_reads_operator_credential(self):
        with patch.object(az_owner.subprocess, "run") as run:
            rc = az_owner.main([
                "job-secret-set-stdin", "--resource-group", "bad/name",
                "--name", "demo-job", "--secret-name", "neon-metadata",
            ])
        self.assertEqual(rc, 2)
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()

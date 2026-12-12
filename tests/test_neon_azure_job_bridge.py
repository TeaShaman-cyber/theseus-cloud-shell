import importlib.util
import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "providers/exe-dev/neon_azure_job_bridge.py"
SPEC = importlib.util.spec_from_file_location("neon_azure_job_bridge", PATH)
bridge = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bridge)


class NeonAzureJobBridgeTests(unittest.TestCase):
    def cfg(self):
        return bridge.Config(
            project_id="plain-demo-123",
            branch="br-demo-123",
            role_name="session_search_worker",
            database_name="feedback_demo",
            pooled=False,
            resource_group="rg-demo",
            job_name="demo-job",
            secret_name="neon-metadata",
        )

    def test_neon_value_is_captured_and_never_returned(self):
        secret = "postgresql://user:fixture-private@example/db?sslmode=require"
        with patch.object(bridge.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, secret + "\n", "")
            value = bridge.read_neon_connection_string(self.cfg())
        self.assertEqual(value, secret)
        argv = run.call_args.args[0]
        self.assertEqual(argv[0], "/usr/local/bin/neon")
        self.assertIn("connection-string", argv)
        self.assertNotIn(secret, argv)

    def test_malformed_neon_output_fails_redacted(self):
        for raw in ["", "not-a-uri", "postgresql://ok\nsecond", "https://wrong"]:
            with self.subTest(raw=raw), patch.object(bridge.subprocess, "run") as run:
                run.return_value = subprocess.CompletedProcess([], 0, raw, "fixture-private")
                with self.assertRaises(bridge.BridgeError) as ctx:
                    bridge.read_neon_connection_string(self.cfg())
                self.assertNotIn("fixture-private", str(ctx.exception))
                if raw:
                    self.assertNotIn(raw, str(ctx.exception))

    def test_invalid_uri_parser_failure_is_redacted(self):
        broken = "postgresql://[fixture-private/db"
        with patch.object(bridge.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, broken, "")
            with self.assertRaises(bridge.BridgeError) as ctx:
                bridge.read_neon_connection_string(self.cfg())
        self.assertEqual(str(ctx.exception), "INVALID_NEON_OUTPUT")

    def test_azure_write_uses_stdin_not_secret_argv(self):
        secret = "postgresql://user:fixture-private@example/db"
        with patch.object(bridge.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, "", "fixture-private")
            bridge.write_azure_job_secret(self.cfg(), secret)
        argv = run.call_args.args[0]
        self.assertEqual(argv[1], "job-secret-set-stdin")
        self.assertNotIn(secret, json.dumps(argv))
        self.assertEqual(run.call_args.kwargs["input"], secret)
        self.assertIs(run.call_args.kwargs["capture_output"], True)

    def test_provider_write_failure_is_redacted_and_not_retried(self):
        with patch.object(bridge.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 9, "fixture-private", "fixture-private")
            with self.assertRaises(bridge.BridgeError) as ctx:
                bridge.write_azure_job_secret(self.cfg(), "postgresql://u:fixture-private@h/db")
        self.assertEqual(run.call_count, 1)
        self.assertEqual(str(ctx.exception), "AZURE_WRITE_FAILED")

    def test_enroll_preserves_baseline_names_and_verifies_new_name(self):
        cfg = self.cfg()
        baseline = {
            "status": "VERIFIED", "names": ["existing"], "refs": ["existing"],
            "state": "Succeeded", "missing_names": [], "missing_refs": [], "dangling_refs": []
        }
        after = {
            "status": "VERIFIED", "names": ["existing", "neon-metadata"], "refs": ["existing"],
            "state": "Succeeded", "missing_names": [], "missing_refs": [], "dangling_refs": []
        }
        with patch.object(bridge, "read_job", side_effect=[baseline, after]) as read_job,              patch.object(bridge, "read_neon_connection_string",
                          return_value="postgresql://u:fixture-private@h/db"),              patch.object(bridge, "write_azure_job_secret") as write:
            receipt = bridge.enroll(cfg)
        self.assertEqual(receipt["states"], ["PLANNED", "ENROLLED", "VERIFIED_METADATA"])
        self.assertEqual(receipt["secret_name"], "neon-metadata")
        self.assertNotIn("fixture-private", json.dumps(receipt))
        self.assertEqual(read_job.call_count, 2)
        write.assert_called_once()

    def test_enroll_detects_lossy_postcondition(self):
        cfg = self.cfg()
        baseline = {
            "status": "VERIFIED", "names": ["existing"], "refs": ["existing"],
            "state": "Succeeded", "missing_names": [], "missing_refs": [], "dangling_refs": []
        }
        after = {
            "status": "VERIFIED", "names": ["neon-metadata"], "refs": [],
            "state": "Succeeded", "missing_names": [], "missing_refs": [], "dangling_refs": []
        }
        with patch.object(bridge, "read_job", side_effect=[baseline, after]),              patch.object(bridge, "read_neon_connection_string",
                          return_value="postgresql://u:fixture-private@h/db"),              patch.object(bridge, "write_azure_job_secret"):
            receipt = bridge.enroll(cfg)
        self.assertEqual(receipt["states"], ["PLANNED", "ENROLLED", "AMBIGUOUS"])
        self.assertEqual(receipt["reason"], "POSTCONDITION_MISMATCH")
        self.assertNotIn("fixture-private", json.dumps(receipt))

    def test_read_only_plan_reuses_existing_inventory(self):
        baseline = {"status": "VERIFIED", "names": ["old"],
                    "refs": ["old"], "state": "Succeeded"}
        with (patch.object(bridge, "read_job", return_value=baseline) as read,
              patch.object(bridge, "read_neon_connection_string") as neon,
              patch.object(bridge, "write_azure_job_secret") as azure):
            receipt = bridge.plan(self.cfg())
        self.assertEqual(receipt["states"], ["PLANNED"])
        self.assertEqual(receipt["secret_present"], False)
        self.assertEqual(receipt["name_count"], 1)
        read.assert_called_once()
        neon.assert_not_called()
        azure.assert_not_called()

    def test_invalid_identifiers_fail_before_provider_calls(self):
        bad = self.cfg()
        bad = bridge.Config(**{**bad.__dict__, "secret_name": "BAD NAME"})
        with (patch.object(bridge.subprocess, "run") as run,
              self.assertRaises(bridge.BridgeError) as ctx):
            bridge.read_neon_connection_string(bad)
        self.assertEqual(str(ctx.exception), "INVALID_INPUT")
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()

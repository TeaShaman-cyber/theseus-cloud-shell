import importlib.util
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / "providers/exe-dev/azure_job_config.py"
SPEC = importlib.util.spec_from_file_location("azure_job_config", PATH)
job = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(job)


class AzureJobConfigTests(unittest.TestCase):
    def test_inventory_and_validation(self):
        raw = {"names": ["other", "neon-demo"], "refs": ["neon-demo"],
               "state": "Succeeded", "ignored": "fixture-private"}
        result = job.inventory(raw, ["neon-demo"], ["neon-demo"])
        self.assertEqual(result["status"], "VERIFIED")
        self.assertNotIn("fixture-private", json.dumps(result))
        self.assertEqual(result["names"], ["neon-demo", "other"])

    def test_missing_and_dangling_refs(self):
        result = job.inventory({"names": ["other"], "refs": ["missing"],
                                "state": "Succeeded"}, ["wanted"], ["wanted"])
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["missing_names"], ["wanted"])
        self.assertEqual(result["dangling_refs"], ["missing"])

    def test_incomplete_inventory_fails_closed(self):
        self.assertEqual(job.inventory({"refs": [], "state": "Succeeded"},
                                       [], [])["status"], "FAILED")

    def test_non_success_provisioning_not_verified(self):
        self.assertEqual(job.inventory({"names": [], "refs": [],
                                        "state": "Updating"}, [], [])["status"], "FAILED")

    def test_read_only_command(self):
        with patch.object(job.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0,
                '{"names":["demo"],"refs":[],"state":"Succeeded"}', "")
            result = job.read_job("demo-group", "demo-job", ["demo"], [])
            args = run.call_args.args[0]
            self.assertEqual(args[1:4], ["containerapp", "job", "show"])
            self.assertNotIn("--show-values", args)
            self.assertIsNone(run.call_args.kwargs.get("timeout"))
            self.assertEqual(result["status"], "VERIFIED")

    def test_invalid_target_never_invokes_provider(self):
        for group, name in [("-invalid", "demo-job"), ("demo-group", "-invalid"),
                            ("demo/group", "demo-job"), ("demo-group", "demo job"),
                            ("demo-group", "demo\njob"), ("demo-group", ""),
                            ("a" * 91, "demo-job"), ("demo-group", "a" * 33)]:
            with self.subTest(group=group, name=name), patch.object(job.subprocess, "run") as run:
                result = job.read_job(group, name, [], [])
                self.assertEqual(result, {"status": "FAILED", "reason": "INVALID_TARGET"})
                run.assert_not_called()

    def test_provider_error_output_is_not_returned(self):
        with patch.object(job.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 1, "fixture-private", "fixture-private")
            result = job.read_job("demo-group", "demo-job", [], [])
        self.assertEqual(result, {"status": "FAILED", "reason": "PROVIDER_READ_FAILED"})

    def test_provider_failure_redacted(self):
        with patch.object(job.subprocess, "run", side_effect=subprocess.TimeoutExpired(
                ["fixture-private"], 1)):
            result = job.read_job("demo-group", "demo-job", [], [])
        self.assertEqual(result["status"], "FAILED")
        self.assertNotIn("fixture-private", json.dumps(result))

    def test_synthetic_preservation_and_idempotence(self):
        fake = job.SyntheticJob({"unrelated": "fixture-A"}, ["unrelated"])
        result = job.exercise(fake, {"neon-demo": "fixture-B"})
        self.assertEqual(result["states"], ["PLANNED", "EXECUTED", "VERIFIED"])
        self.assertEqual(fake.entries, {"unrelated": "fixture-A", "neon-demo": "fixture-B"})
        result = job.exercise(fake, {"neon-demo": "fixture-B"})
        self.assertEqual(result["states"], ["PLANNED", "VERIFIED"])
        self.assertEqual(fake.writes, 1)
        self.assertNotIn("fixture-B", json.dumps(result))

    def test_synthetic_failure_and_no_retry(self):
        fake = job.SyntheticJob({"unrelated": "fixture-A"}, ["unrelated"], fail=True)
        result = job.exercise(fake, {"neon-demo": "fixture-B"})
        self.assertEqual(result["states"], ["PLANNED", "FAILED"])
        self.assertEqual(fake.entries, {"unrelated": "fixture-A"})
        self.assertEqual(fake.writes, 1)
        self.assertNotIn("fixture-B", json.dumps(result))

    def test_independent_readback_detects_loss(self):
        class Broken(job.SyntheticJob):
            def replace(self, entries):
                super().replace({"neon-demo": entries["neon-demo"]})
        fake = Broken({"unrelated": "fixture-A"}, ["unrelated"])
        self.assertEqual(job.exercise(fake, {"neon-demo": "fixture-B"})["states"],
                         ["PLANNED", "EXECUTED", "FAILED"])

    def test_failed_write_distinguishes_unchanged_from_partial_mutation(self):
        class Partial(job.SyntheticJob):
            def replace(self, entries):
                super().replace({"neon-demo": entries["neon-demo"]})
                raise RuntimeError("fixture-private")

        original = {"unrelated": "fixture-A"}
        for adapter, unchanged in [(job.SyntheticJob(original, ["unrelated"], fail=True), True),
                                   (Partial(original, ["unrelated"]), False)]:
            with self.subTest(unchanged=unchanged):
                receipt = job.exercise(adapter, {"neon-demo": "fixture-B"})
                self.assertEqual(receipt["states"], ["PLANNED", "FAILED"])
                self.assertIs(receipt["synthetic_unchanged"], unchanged)
                self.assertEqual(adapter.writes, 1)
                self.assertNotIn("fixture-", json.dumps(receipt))

    def test_independent_readback_detects_reference_loss(self):
        class Broken(job.SyntheticJob):
            def replace(self, entries):
                super().replace(entries)
                self.refs.clear()

        fake = Broken({"unrelated": "fixture-A"}, ["unrelated"])
        receipt = job.exercise(fake, {"neon-demo": "fixture-B"})
        self.assertEqual(receipt["states"], ["PLANNED", "EXECUTED", "FAILED"])
        self.assertEqual(receipt["readback"]["missing_refs"], ["unrelated"])

    def test_invalid_baseline_does_not_write(self):
        fake = job.SyntheticJob({"unrelated": "fixture-A"}, ["missing"])
        receipt = job.exercise(fake, {"neon-demo": "fixture-B"})
        self.assertEqual(receipt["states"], ["PLANNED", "FAILED"])
        self.assertEqual(receipt["reason"], "INVALID_BASELINE")
        self.assertEqual(fake.writes, 0)

    def test_unexpected_metadata_name_is_not_verified(self):
        class Broken(job.SyntheticJob):
            def metadata(self):
                raw = super().metadata()
                if self.writes:
                    raw["names"].append("unexpected")
                return raw

        fake = Broken({"unrelated": "fixture-A"}, ["unrelated"])
        self.assertEqual(job.exercise(fake, {"neon-demo": "fixture-B"})["states"],
                         ["PLANNED", "EXECUTED", "FAILED"])

    def test_real_adapter_rejected_by_synthetic_path(self):
        with self.assertRaises(TypeError):
            job.exercise(object(), {"neon-demo": "fixture-B"})

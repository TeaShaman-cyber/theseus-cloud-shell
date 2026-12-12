"""Synthetic-only tests for scoped Neon Functions/Azure Job token pairing."""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "providers/exe-dev/index_source_pair.py"
SPEC = importlib.util.spec_from_file_location("index_source_pair", MODULE)
pair = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = pair
SPEC.loader.exec_module(pair)

FIXTURE = "synthetic-token-" + "x" * 50


class IndexSourcePairTests(unittest.TestCase):
    def config(self):
        return pair.Config(
            project_id="demo-project-123", branch_id="br-demo-123",
            function="ssrouter2", group="rg-demo", job="demo-job",
        )

    def before(self):
        return {"active_id": 16, "names": {"PRESENT", "SESSION_SEARCH_INDEX_SOURCE_TOKEN"}}

    def after(self):
        return {"active_id": 17, "names": {"PRESENT", "SESSION_SEARCH_INDEX_SOURCE_TOKEN"}}

    def test_success_receipt_redacted_and_ordered(self):
        order = []
        with (
            patch.object(pair, "get_function", side_effect=[self.before(), self.after()]),
            patch.object(pair, "get_azure_job", side_effect=[
                {"names": {"old"}, "refs": {"old"}, "trigger": "Manual"},
                {"names": {"old", "index-source-token"}, "refs": {"old", "index-source-token"},
                 "env_names": {"SESSION_SEARCH_INDEX_SOURCE_TOKEN"}, "trigger": "Manual"},
            ]),
            patch.object(pair.secrets, "token_urlsafe", return_value=FIXTURE),
            patch.object(pair, "write_azure_secret", side_effect=lambda *a: order.append("azure")),
            patch.object(pair, "deploy_neon", side_effect=lambda *a: order.append("neon")),
            patch.object(pair, "probe_source", side_effect=lambda *a: order.append("probe")),
            patch.object(pair, "set_azure_ref", side_effect=lambda *a: order.append("ref")),
        ):
            receipt = pair.pair(self.config())
        self.assertEqual(order, ["azure", "neon", "probe", "ref"])
        self.assertEqual(receipt["states"][-1], "VERIFIED_PAIR")
        self.assertNotIn(FIXTURE, json.dumps(receipt))

    def test_neon_failure_does_not_activate_azure_env(self):
        with (
            patch.object(pair, "get_function", return_value=self.before()),
            patch.object(pair, "get_azure_job", return_value={"names": set(), "refs": set(), "trigger": "Manual"}),
            patch.object(pair.secrets, "token_urlsafe", return_value=FIXTURE),
            patch.object(pair, "write_azure_secret"),
            patch.object(pair, "deploy_neon", side_effect=pair.PairError("NEON_DEPLOY_FAILED")) as deploy,
            patch.object(pair, "set_azure_ref") as activate,
        ):
            receipt = pair.pair(self.config())
        self.assertEqual(deploy.call_count, 1)
        activate.assert_not_called()
        self.assertEqual(receipt["states"][-1], "AMBIGUOUS")
        self.assertNotIn(FIXTURE, json.dumps(receipt))

    def test_no_secret_in_azure_argv(self):
        with patch.object(pair.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, b"", b"")
            pair.write_azure_secret(self.config(), FIXTURE)
        args = run.call_args.args[0]
        self.assertEqual(args[1], "job-secret-set-stdin")
        self.assertNotIn(FIXTURE, repr(args))
        self.assertEqual(run.call_args.kwargs["input"], FIXTURE.encode())
        self.assertEqual(run.call_args.kwargs["stdout"], subprocess.DEVNULL)

    def test_invalid_target_prevents_any_mutation(self):
        cfg = pair.Config(
            project_id="demo-project-123", branch_id="br-demo-123",
            function="BAD FUNCTION", group="rg-demo", job="demo-job",
        )
        with (patch.object(pair, "write_azure_secret") as write,
              self.assertRaises(pair.PairError)):
            pair.pair(cfg)
        write.assert_not_called()


    def test_multipart_contains_exactly_one_secret_key(self):
        media, body = pair._multipart_environment(FIXTURE)
        self.assertIn("multipart/form-data; boundary=", media)
        self.assertEqual(body.count(b'name="environment"'), 1)
        self.assertIn(json.dumps({pair.TOKEN_ENV: FIXTURE}, separators=(",", ":")).encode(), body)
        self.assertNotIn(b"zip", body)
        self.assertNotIn(b"config", body)

    def test_failed_azure_enrollment_never_updates_neon(self):
        with (
            patch.object(pair, "get_function", return_value=self.before()),
            patch.object(pair, "get_azure_job", return_value={"names": set(), "refs": set(), "trigger": "Manual"}),
            patch.object(pair, "write_azure_secret", side_effect=pair.PairError("AZURE_WRITE_FAILED")) as write,
            patch.object(pair, "deploy_neon") as deploy,
        ):
            receipt = pair.pair(self.config())
        self.assertEqual(write.call_count, 1)
        deploy.assert_not_called()
        self.assertEqual(receipt["states"][-1], "FAILED")

    def test_failed_source_probe_never_activates_job_environment(self):
        with (
            patch.object(pair, "get_function", side_effect=[self.before(), self.after()]),
            patch.object(pair, "get_azure_job", return_value={"names": set(), "refs": set(), "trigger": "Manual"}),
            patch.object(pair, "write_azure_secret"),
            patch.object(pair, "deploy_neon"),
            patch.object(pair, "probe_source", side_effect=pair.PairError("SOURCE_AUTH_UNVERIFIED")),
            patch.object(pair, "set_azure_ref") as activate,
        ):
            receipt = pair.pair(self.config())
        activate.assert_not_called()
        self.assertEqual(receipt["states"][-1], "AMBIGUOUS")

    def test_provider_readback_failure_after_deploy_is_ambiguous(self):
        with (
            patch.object(pair, "get_function", side_effect=[
                self.before(), pair.PairError("NEON_READ_FAILED"),
            ]),
            patch.object(pair, "get_azure_job", return_value={"names": set(), "refs": set(), "trigger": "Manual"}),
            patch.object(pair, "write_azure_secret"),
            patch.object(pair, "deploy_neon"),
            patch.object(pair, "set_azure_ref") as activate,
        ):
            receipt = pair.pair(self.config())
        self.assertEqual(receipt["states"][-1], "AMBIGUOUS")
        activate.assert_not_called()


    def test_auth_probe_accepts_only_post_authorization_invalid_input(self):
        from urllib.error import HTTPError
        with (
            patch.object(pair, "get_function", return_value={
                "url": "https://demo.compute.example.neon.tech/",
            }),
            patch.object(pair.urllib.request, "urlopen", side_effect=HTTPError(
                "https://demo.compute.example.neon.tech/index-source",
                400, "Bad Request", {}, None,
            )),
        ):
            pair.probe_source(self.config(), FIXTURE)

    def test_auth_probe_rejects_unauthorized(self):
        from urllib.error import HTTPError
        with (
            patch.object(pair, "get_function", return_value={
                "url": "https://demo.compute.example.neon.tech/",
            }),
            patch.object(pair.urllib.request, "urlopen", side_effect=HTTPError(
                "https://demo.compute.example.neon.tech/index-source",
                401, "Unauthorized", {}, None,
            )),
            self.assertRaises(pair.PairError) as ctx,
        ):
            pair.probe_source(self.config(), FIXTURE)
        self.assertEqual(str(ctx.exception), "SOURCE_AUTH_UNVERIFIED")

    def test_existing_destination_token_is_not_overwritten(self):
        with (
            patch.object(pair, "get_function", return_value=self.before()),
            patch.object(pair, "get_azure_job", return_value={
                "names": {"index-source-token"}, "refs": set(), "trigger": "Manual",
            }),
            patch.object(pair, "write_azure_secret") as write,
        ):
            receipt = pair.pair(self.config())
        self.assertEqual(receipt["states"][-1], "FAILED")
        write.assert_not_called()


if __name__ == "__main__":
    unittest.main()

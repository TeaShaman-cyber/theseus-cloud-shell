#!/usr/bin/env python3
"""Offline provider-shaped projection tests (requires jmespath==1.0.1)."""
import importlib.util
import json
from pathlib import Path
import unittest

import jmespath

PATH = Path(__file__).resolve().parents[2] / "providers/exe-dev/azure_job_config.py"
SPEC = importlib.util.spec_from_file_location("azure_job_config", PATH)
job = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(job)


class AzureProjectionTests(unittest.TestCase):
    def fixture(self):
        names = ["env-demo", "init-demo", "registry-demo", "scale-demo", "volume-demo",
                 "unreferenced"]
        return {"properties": {
            "configuration": {
                "secrets": [{"name": name, "value": "fixture-private"} for name in names],
                "registries": [{"passwordSecretRef": "registry-demo"}],
                "eventTriggerConfig": {"scale": {"rules": [
                    {"auth": [{"secretRef": "scale-demo"}]}]}},
            },
            "template": {
                "containers": [{"env": [{"secretRef": "env-demo"},
                                        {"value": "fixture-private"}]}],
                "initContainers": [{"env": [{"secretRef": "init-demo"}]}],
                "volumes": [{"storageType": "Secret",
                             "secrets": [{"secretRef": "volume-demo", "path": "demo"}]},
                            {"storageType": "EmptyDir"}],
            },
            "provisioningState": "Succeeded",
        }}

    def test_explicit_references_and_redaction(self):
        raw = self.fixture()
        projected = jmespath.search(job.QUERY, raw)
        self.assertEqual(set(projected["refs"]),
                         {"env-demo", "init-demo", "registry-demo", "scale-demo", "volume-demo"})
        receipt = job.inventory(projected, ["volume-demo"], ["volume-demo"])
        self.assertEqual(receipt["status"], "VERIFIED")
        self.assertNotIn("fixture-private", json.dumps(projected))

    def test_implicit_all_secret_volume(self):
        for volume in [{"storageType": "Secret"}, {"storageType": "Secret", "secrets": []}]:
            with self.subTest(volume=volume):
                raw = self.fixture()
                raw["properties"]["template"]["volumes"] = [volume]
                projected = jmespath.search(job.QUERY, raw)
                self.assertEqual(set(projected["refs"]), set(projected["names"]))

    def test_empty_configuration(self):
        raw = {"properties": {"configuration": {"secrets": []},
                              "template": {"containers": []},
                              "provisioningState": "Succeeded"}}
        self.assertEqual(jmespath.search(job.QUERY, raw),
                         {"names": [], "refs": [], "state": "Succeeded"})


if __name__ == "__main__":
    unittest.main()

"""Offline checks for the provider-held Layerbase control-plane probe."""
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import Mock

path = Path(__file__).resolve().parents[1] / "providers/exe-dev/layerbase_probe.py"
spec = importlib.util.spec_from_file_location("layerbase_probe", path)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class LayerbaseProbeTests(unittest.TestCase):
    def fixture(self):
        return Mock(side_effect=[
            {"integrations": [{"name": "layerbase", "secret": "not-output"}]},
            {"user": {"id": "owner-id", "plan": "free", "email": "not-output"},
             "apiKey": {"secret": "not-output"},
             "usage": {"programmaticCreates": {"used": 1, "limit": 5}}},
            {"databases": [{"id": "db-id", "password": "not-output"}]},
        ])

    def test_only_safe_summary_and_fixed_read_routes(self):
        read = self.fixture()
        self.assertEqual(probe.check(read), {
            "status": "VERIFIED", "attached": True, "plan": "free",
            "databases": 1, "programmatic_creates": {"used": 1, "limit": 5},
        })
        self.assertEqual([x.args[0] for x in read.call_args_list], [
            "https://reflection.int.exe.xyz/integrations",
            "https://layerbase.int.exe.xyz/v1/me",
            "https://layerbase.int.exe.xyz/v1/databases",
        ])

    def test_unattached_stops_before_api_call(self):
        read = Mock(return_value={"integrations": []})
        with self.assertRaises(ValueError):
            probe.check(read)
        self.assertEqual(read.call_count, 1)

    def test_invalid_quota_and_missing_identity_fail_closed(self):
        for identity in [
            {"user": {"plan": "free"}, "usage": {}},
            {"user": {"id": "owner", "plan": "free"},
             "usage": {"programmaticCreates": {"used": True, "limit": 5}}},
        ]:
            with self.subTest(identity=identity):
                read = Mock(side_effect=[{"integrations": [{"name": "layerbase"}]}, identity])
                with self.assertRaises(ValueError):
                    probe.check(read)
                self.assertEqual(read.call_count, 2)

"""Cloud gateway tests. No credentials, network traffic or radio hardware needed."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cloud import gateway
from simulation import DEMO, transmit
from tracking import IDS, Session
from uplink import UplinkPositionStream


class CloudTests(unittest.TestCase):
    def test_only_safe_fields_and_bounded_trails(self):
        session = Session("live", DEMO, clock=lambda: 42.)
        for i in IDS:
            session.link(i, "connected", address="private", error="private")
        transmit(session, UplinkPositionStream(DEMO, settle_s=0), 0, 42.)
        state = session.snapshot()
        for tag in state["tags"]:
            tag["fix"]["debug"] = "private"
            tag["trail"] = [[x, x/3] for x in range(60)]
        view = gateway.reduced(state)
        data = json.dumps(view, allow_nan=False)
        self.assertNotIn("private", data)
        self.assertNotIn("heard_at", data)
        self.assertLess(len(data), 32768)
        self.assertEqual(len(view["anchors"]), 4)
        self.assertEqual(len(view["tags"]), 2)
        for tag in view["tags"]:
            self.assertEqual(len(tag["trail"]), 24)
            self.assertEqual(tag["trail"][-1], [59, 19.67])
            self.assertIn("sigma_xy_m", tag["fix"])
            self.assertIn("rms_m", tag["fix"])

    def test_demo_stops_publishing_locations(self):
        for mode in ("demo", "stop", "unknown"):
            self.assertEqual(gateway.reduced({"mode": mode, "tags": ["private"]}),
                             {"mode": "stop", "anchors": [], "tags": [], "layout": None})

    def test_ages_alone_dont_trigger_uploads(self):
        now = 0.
        session = Session("live", clock=lambda: now)
        event = dict(type="raw", anchor=1, tag=1)
        session.emit(event)
        original = gateway.signature(session.snapshot())
        now += 1
        self.assertEqual(original, gateway.signature(session.snapshot()))
        session.emit(event)
        self.assertNotEqual(original, gateway.signature(session.snapshot()))

    def test_heartbeat_and_private_key_isolation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(gateway, "VAULT", Path(tmp)/".env.uwb"):
            self.assertEqual(gateway.prepare(), gateway.prepare())
            relay = gateway.Relay()
            self.assertNotEqual(relay.keys["viewer"], relay.keys["gateway"])
            self.assertNotIn(gateway.VAULT.name, gateway.STATIC)
            auth = {"access_token": "jwt", "expires_in": 3600,
                    "user": {"app_metadata": {"uwb_role": "gateway"}}}
            with patch.object(gateway, "login", return_value=auth) as login, \
                    patch.object(gateway, "api") as api, \
                    patch.object(gateway.time, "monotonic", side_effect=[1, 9, 11]):
                for _ in range(3):
                    relay.publish({"mode": "stop"})
                login.assert_called_once_with(relay.keys["gateway"])
                self.assertEqual(api.call_count, 2)
                self.assertNotIn(relay.keys["gateway"], str(api.call_args))

    def test_pages_files_are_public_assets_only(self):
        self.assertEqual(gateway.STATIC, {"index.html", "remote.js", "monitor.css",
                         "map.css", "map.js", "grid.js", "mark.svg", "project.json"})
        self.assertTrue(gateway.PROJECT["key"].startswith("sb_publishable_"))
        for name in gateway.STATIC:
            src = gateway.ROOT / name
            if not src.exists():
                src = gateway.SOFTWARE / name
            body = src.read_text(encoding="utf-8")
            self.assertNotIn("sb_secret_", body)
            self.assertNotIn("SERVICE_ROLE", body)


if __name__ == "__main__":
    unittest.main()

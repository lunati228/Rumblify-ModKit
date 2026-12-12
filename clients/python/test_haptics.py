"""Offline contract checks. Run with python -m unittest discover -s clients/python."""
import json
import unittest
from unittest.mock import patch

from rumblify_client import RumblifyClient


class HapticTests(unittest.TestCase):
    def setUp(self):
        with patch("rumblify_client.socket.socket") as socket:
            self.client = RumblifyClient("sample", port=49455)
            self.send = socket.return_value.sendto
        self.addCleanup(self.client.close)

    def test_cues_share_sequence_but_keep_their_own_fields(self):
        c = self.client
        self.assertFalse(c.play("footstep"))
        self.assertTrue(c.send_hello('Rain "test"', "1"))
        self.assertTrue(c.set("rain", 0.35))
        self.assertTrue(c.play("footstep", side="left", intensity=0.6))
        self.assertTrue(c.send_off())
        self.assertTrue(c.stop("rain"))
        packets = [json.loads(call.args[0]) for call in self.send.call_args_list]
        self.assertEqual(list(range(5)), [p["seq"] for p in packets])
        self.assertEqual("off", packets[3]["pkt"])
        for index, fields in [
            (1, dict(action="set", cue="rain", intensity=0.35)),
            (2, dict(action="play", cue="footstep", side="left", intensity=0.6)),
            (4, dict(action="stop", cue="rain")),
        ]:
            self.assertEqual(packets[index], dict(protocol="rumblify.modapi", rumblify=1,
                             game="sample", seq=index, pkt="haptic", mod='Rain "test"', **fields))

    def test_an_equipment_hook_can_omit_unknown_ammo(self):
        self.assertTrue(self.client.send_state(weapon_type="handgun"))
        packet = json.loads(self.send.call_args.args[0])
        self.assertEqual("handgun", packet["weapon_type"])
        self.assertNotIn("ammo", packet)
        self.assertFalse(self.client.send_state())

    def test_quickstart_reports_two_steps_and_stops_rain_on_exit(self):
        import runpy
        from pathlib import Path
        from unittest.mock import Mock

        demo = runpy.run_path(str(Path(__file__).resolve().parents[2] / "haptics" / "demo.py"))
        demo["walk"](self.client, pause=lambda _: None)
        packets = [json.loads(c.args[0]) for c in self.send.call_args_list]
        self.assertEqual(["hello", "play", "play", "set", "set", "set", "stop"],
                         [p.get("action", p["pkt"]) for p in packets])
        self.assertEqual(["left", "right"], [p["side"] for p in packets[1:3]])
        self.assertEqual("rain", packets[-1]["cue"])
        with self.assertRaises(KeyboardInterrupt):
            demo["walk"](self.client, pause=Mock(side_effect=[None, None, KeyboardInterrupt]))
        self.assertEqual("stop", json.loads(self.send.call_args.args[0])["action"])

    def test_invalid_inputs_never_send(self):
        c = self.client
        self.assertTrue(c.send_hello("Steps", "1"))
        for value in (float("nan"), float("inf"), -0.1, 1.01, True, None, "1"):
            self.assertFalse(c.set("rain", value))
            self.assertFalse(c.play("footstep", intensity=value))
        self.assertFalse(c.play("rain"))
        self.assertFalse(c.play("footstep", side="front"))
        self.assertFalse(c.set("footstep", 1))
        self.assertFalse(c.stop("footstep"))
        self.send.assert_called_once()
        self.assertTrue(c.set("rain", 0))
        self.assertTrue(c.play("footstep"))
        self.assertTrue(c.send_hello("x" * 65, "1"))
        self.assertFalse(c.play("footstep"))
        self.assertTrue(c.send_hello("Valid", "1"))
        self.send.side_effect = OSError()
        self.assertFalse(c.stop("rain"))

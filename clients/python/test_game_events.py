"""Exercise the hook template without a game, an app, a controller or a network."""
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

from rumblify_client import RumblifyClient


class GameEventsTests(unittest.TestCase):
    def setUp(self):
        template = Path(__file__).resolve().parents[2] / "examples" / "game_events.py"
        actions = runpy.run_path(str(template))["GameEvents"]
        with patch("rumblify_client.socket.socket") as sock:
            self.client = RumblifyClient("sample", port=49455)
            self.send = sock.return_value.sendto
        self.addCleanup(self.client.close)
        self.hooks = actions(self.client)

    def packets(self):
        return [json.loads(call.args[0]) for call in self.send.call_args_list]

    def test_equipment_weather_and_steps_share_one_client(self):
        self.hooks.on_equip("handgun")
        self.hooks.on_rain(0.35)
        self.hooks.on_step("left")
        self.hooks.once_per_second()
        self.hooks.on_equip("assault_rifle")
        self.hooks.on_unequip()
        self.hooks.once_per_second()
        self.hooks.on_rain(0)
        self.hooks.once_per_second()
        p = self.packets()
        self.assertEqual(["hello", "state", "haptic", "haptic", "state", "haptic",
                          "state", "event", "haptic", "haptic"], [m["pkt"] for m in p])
        self.assertEqual(list(range(len(p))), [m["seq"] for m in p])
        self.assertEqual("handgun", p[1]["weapon_type"])
        self.assertNotIn("ammo", p[1])
        self.assertEqual("left", p[3]["side"])
        self.assertEqual("assault_rifle", p[6]["weapon_type"])
        self.assertEqual("castoff", p[7]["event"])
        self.assertEqual(0.35, p[8]["intensity"])
        self.assertEqual("stop", p[-1]["action"])

    def test_fire_uses_only_observed_counts_and_updates_the_next_snapshot(self):
        self.hooks.on_equip("handgun", ammo=3, ammo_max=8)
        self.hooks.on_fire(2)
        self.hooks.once_per_second()
        self.hooks.on_fire()
        self.hooks.once_per_second()
        p = self.packets()
        self.assertEqual("fire", p[2]["event"])
        self.assertNotIn("ammo_max", p[2])
        self.assertEqual(2, p[3]["ammo"])
        self.assertNotIn("ammo", p[4])
        self.assertNotIn("ammo", p[5])

    def test_end_of_session_releases_both_sources(self):
        self.hooks.on_equip("handgun")
        self.hooks.on_rain(1)
        self.hooks.close()
        self.assertEqual("off", self.packets()[-2]["pkt"])
        self.assertEqual("stop", self.packets()[-1]["action"])
        self.assertFalse(self.client.send_off())

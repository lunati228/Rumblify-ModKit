"""Rumblify ModKit: 10-minute UDP quickstart demo (MIT).

Start Rumblify with a virtual controller output (not Passthrough) and set
Adaptive triggers (or Impulse triggers) to Game & mods, then run:
    python examples/udp-quickstart/send_demo.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

CLIENTS_PYTHON = Path(__file__).resolve().parents[2] / "clients" / "python"
sys.path.insert(0, str(CLIENTS_PYTHON))

from rumblify_client import RumblifyClient, SIDE_OFF  # noqa: E402


def pause(label: str, seconds: float = 3.0) -> None:
    print(f"-> {label} (pull L2/R2 to feel it)")
    time.sleep(seconds)


def main() -> None:
    with RumblifyClient("modkit-demo") as client:
        print(f"Sending Mod API v1 UDP messages to 127.0.0.1:{client.port}")
        client.send_hello("ModKit Quickstart Demo", "1.0.0")

        client.send_state(weapon_type="handgun", ammo=12, ammo_max=15, is_aiming=True)
        pause("Handgun (12/15 loaded)")

        client.send_event("fire", weapon_type="handgun", ammo=11)
        client.send_state(weapon_type="handgun", ammo=0, ammo_max=15, is_aiming=True)
        pause("Handgun empty (0/15 -> empty-gun click)")

        client.send_state(weapon_type="shotgun", ammo=6, ammo_max=6, is_aiming=True)
        pause("Shotgun (6/6 loaded)")

        client.send_effect(
            left={"preset": "soft_wall", "strength": 110, "start": 2},
            right={"preset": "two_stage_click", "strength": 160},
        )
        pause("Custom effect (L2 soft_wall, R2 two_stage_click)")

        client.send_effect(left=SIDE_OFF)
        pause("L2 turned off, R2 stays two_stage_click", seconds=2.0)

        client.send_off()
        print("-> Released both triggers (off).")


if __name__ == "__main__":
    main()

"""Report two footsteps, then three seconds of rain. Run with Rumblify open."""
import sys
import time
from pathlib import Path


def walk(client, pause=time.sleep):
    client.send_hello("Weather and steps", "1.0")
    client.play("footstep", side="left")
    pause(0.5)
    client.play("footstep", side="right")
    pause(0.5)
    try:
        for amount in (0.35, 0.7, 0.7):
            client.set("rain", amount)
            pause(1)
    finally:
        client.stop("rain")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "clients" / "python"))
    from rumblify_client import RumblifyClient

    with RumblifyClient("modkit-demo") as client:
        print(f"Sending two steps and rain to Rumblify on port {client.port}.")
        walk(client)

"""Copy this file and rumblify_client.py into your mod.

Create one instance when the mod loads, for example:

    from rumblify_client import RumblifyClient
    from game_events import GameEvents

    hooks = GameEvents(RumblifyClient("mygame"))

Connect your game's local player callbacks to hooks.on_equip("handgun"),
hooks.on_rain(0.35), hooks.on_step("left"), etc. Call hooks.once_per_second()
from the game's timer while playing, and hooks.close() on unload.
Use the game's actual data. Do not send an ammo count you don't know.
"""


class GameEvents:
    def __init__(self, client):
        self.client = client
        self.equipped = None
        self.rain = 0
        self.client.send_hello("Weather and equipment", "1.0")

    def on_equip(self, weapon_type, *, ammo=None, ammo_max=None):
        """Map the game's current item to a name from RECIPES.md. Call again on changes."""
        if not weapon_type:
            return self.on_unequip()
        self.equipped = dict(weapon_type=weapon_type, ammo=ammo, ammo_max=ammo_max)
        return self.client.send_state(**self.equipped)

    def on_fire(self, ammo_left=None):
        """Report a local fire event. Omit a remaining count that the game doesn't expose."""
        if not self.equipped:
            return False
        self.equipped["ammo"] = ammo_left
        return self.client.send_event("fire", ammo=ammo_left)

    def on_unequip(self):
        self.equipped = None
        return self.client.send_castoff()

    def on_step(self, side="both"):
        """Call once per local footfall. Pass left or right when the game knows which."""
        return self.client.play("footstep", side=side)

    def on_rain(self, amount):
        """Call when the rain changes. Zero is dry and one is the heaviest rain."""
        self.rain = amount
        if not amount:
            return self.client.stop("rain")
        return self.client.set("rain", amount)

    def once_per_second(self):
        """Use a game timer. Never sleep inside the game callback."""
        if self.equipped:
            self.client.send_state(**self.equipped)
        if self.rain:
            self.client.set("rain", self.rain)

    def close(self):
        self.client.send_off()
        self.client.stop("rain")
        self.client.close()

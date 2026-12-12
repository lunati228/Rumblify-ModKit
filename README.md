# Rumblify ModKit

Hi, I'm Raivy, the developer of [Rumblify](https://store.steampowered.com/app/5627090/Rumblify/).

Say you've found the moment it starts raining in your game. Tell Rumblify how hard it's raining and
I'll handle the rest in the app. A player with a DualSense can feel the drops through HD haptics.
Someone playing on an Xbox controller, a DUALSHOCK 4 or a budget pad can feel them through ordinary
rumble. You write the hook once.

You can do the same for trigger effects. Tell Rumblify what the player equipped or pick a preset.
The app handles the timing, the mix with the game's own vibration and the conversion for each controller.

I started out making trigger mods myself. I wanted the hard part to be finding that game event.
Once you've found it, copy [one client file](#whats-in-the-kit) and connect the callback.

[Download the kit](https://github.com/lunati228/Rumblify-ModKit/archive/refs/heads/main.zip) · [Pick a recipe](RECIPES.md) · [Browse trigger effects](EFFECTS.md) · [Rain and footsteps](haptics/README.md)

## Try it first

1. Start Rumblify on Windows with your controller connected. Use a build that supports the events you want to send.
2. Set the controller games see to PS5, PS4 or Xbox 360. Mods pause while games see your real controller (Passthrough).
3. Open Adaptive triggers (Impulse triggers on an Xbox controller) and pick Game & mods. For rain and footsteps, keep
   game vibration and converted game haptics on.
4. Unzip the kit. From its folder, try either demo with Python 3.10 or newer.

   ```bash
   python examples/udp-quickstart/send_demo.py   # pull L2 and R2 as it steps through a few weapons
   python haptics/demo.py                         # two footsteps, then rain
   ```

## Hook it to your game

Copy [the Python client](clients/python/rumblify_client.py) and [the callback template](examples/game_events.py)
next to your mod. Connect the functions below to the equivalent events in your game. Pick a game ID
of up to 32 lowercase letters, digits or hyphens.

```python
from rumblify_client import RumblifyClient
from game_events import GameEvents

hooks = GameEvents(RumblifyClient("mygame"))

def on_equipment_changed(item):
    # Replace these two example IDs with the IDs your game reports.
    recipes = {"pistol_01": "handgun", "rifle_01": "assault_rifle"}
    hooks.on_equip(recipes.get(item))  # An unknown item releases the triggers.

def on_shot_fired(ammo_left=None):
    hooks.on_fire(ammo_left)

def on_weather_changed(amount):
    hooks.on_rain(amount)              # 0 = dry, 1 = downpour

def on_local_footstep(foot):
    hooks.on_step(foot)                # "left", "right" or "both"

def every_second():
    hooks.once_per_second()            # Use a game timer, never a blocking loop.

def on_exit():
    hooks.close()
```

If you only want rain, keep the weather, timer and exit callbacks. You don't need to send
trigger events. For triggers alone, leave out the weather and footstep callbacks.

You can pass a real magazine count with `hooks.on_equip("handgun", ammo=6, ammo_max=12)`.
Call it again on reload. Leave unknown counts out. An unknown count and an empty magazine feel different.

Want to pick the trigger feel directly? Use the same client and choose **one** of these calls
in your callback in place of `on_equip`. Repeat your active pick once a second and call
`hooks.client.send_off()` to release it.

```python
hooks.client.send_recipe("assault_rifle")                 # Both triggers
hooks.client.send_effect(right={"preset": "pistol_click"})  # Right trigger only
```

Browse all [14 recipes](RECIPES.md) or [17 trigger effects](EFFECTS.md). A preset works for
other game events too, like charging a spell or pressing a brake pedal.

## Renew and stop

- While something is in hand, resend its state about once a second. Rumblify releases a game's triggers 15 seconds
  after its last trigger message.
- While it rains, resend the rain level once a second. Rain stops three seconds after the last update. Each
  footstep ends by itself.
- When the player puts the weapon away or opens a menu, call `hooks.on_unequip()`. When the rain ends, send one
  `hooks.on_rain(0)`.
- On exit, release both. Releasing the triggers leaves rain alone, and rain never keeps the triggers alive.
- Report the local player only, and send the same calls on every controller. There's no need for DualSense or Xbox
  versions of your hooks.

## What players feel

The kit is free. What players feel depends on their controller and their Rumblify edition.

| Controller | Trigger events | Rain and footsteps |
|---|---|---|
| DualSense, DualSense Edge | Free. The adaptive triggers push back | Free |
| Xbox One, Xbox Series | Pro. Plays as vibration in the impulse trigger motors | Pro, as rumble |
| Flydigi Apex 3, 4 and 5 (receiver or cable) | Pro, resistance | Pro, as rumble |
| Flydigi Apex 6 and 6 Pro (receiver or cable) | Pro, vibration | Pro, as rumble or waveforms on supported linear grips |
| DUALSHOCK 4, Switch Pro and other rumble pads without trigger motors | No trigger effects | Pro, as rumble |

You can try supported Pro effects in the free app. Keep the relevant page open and Rumblify in
front for the three-minute trial. You can try again after a three-minute pause.

Rain and footsteps need a Rumblify version that supports haptic events. On a DualSense over Bluetooth they can play as
HD haptics. DualSense USB HD playback is limited to development builds. Apex 6 grip waveforms
need a build with Apex routing and compatible firmware. Windows hardware testing is still open.

## How messages reach Rumblify

The Python, C# and C++ clients send UDP to `127.0.0.1` and read the port from `%LocalAppData%\Rumblify\udp_port.txt`
themselves. That works in any game whose mod loader can open a socket.

REFramework Lua can't open sockets, so the Lua client appends to a bridge file instead. Rumblify watches that file only
for Resident Evil 2, 3, 4, 7, Village and Requiem. For sandboxed Lua in other games, use a native plugin that can send
UDP. [CONNECTING.md](CONNECTING.md) covers both paths and what to check if you feel nothing.
Use a supported mod loader and the game's own offline modding interfaces.

## What's in the kit

Clients, each with the same calls (`send_state`, `send_event`, `play`, `set`, `stop` and so on, in each language's
naming style):

- [`clients/python/rumblify_client.py`](clients/python/rumblify_client.py): Python 3, standard library only
- [`clients/csharp/RumblifyClient.cs`](clients/csharp/RumblifyClient.cs): one C# file with no dependencies, for BepInEx,
  MelonLoader or ScriptHookVDotNet
- [`clients/cpp/rumblify_client.hpp`](clients/cpp/rumblify_client.hpp): header-only C++17 (Winsock2)
- [`clients/lua-reframework/rumblify_bridge.lua`](clients/lua-reframework/rumblify_bridge.lua): REFramework Lua, file
  bridge

### Examples

- [`examples/game_events.py`](examples/game_events.py): a Python hook class to copy into your mod
- [`examples/udp-quickstart/send_demo.py`](examples/udp-quickstart/send_demo.py): weapons, an empty magazine, a custom
  effect and release
- [`haptics/demo.py`](haptics/demo.py): footsteps and rain
- [`examples/reframework-generic/RumblifyExample.lua`](examples/reframework-generic/RumblifyExample.lua): a commented
  REFramework Lua template

### Reference

- [triggers/README.md](triggers/README.md) and [haptics/README.md](haptics/README.md): each feature with the call names
  for C#, C++ and Lua
- [PROTOCOL.md](PROTOCOL.md): every message, field and limit
- [RECIPES.md](RECIPES.md): the 14 weapon classes
- [EFFECTS.md](EFFECTS.md): the 17 trigger effects and their settings
- [CONNECTING.md](CONNECTING.md): UDP, the file bridge and troubleshooting

## Check your setup offline

From the kit folder, run `python -B -m unittest discover -s clients/python`. The tests use fake events
and local sockets. To check the Lua file bridge, run `lua clients/lua-reframework/test_haptics.lua`
with Lua 5.3 or newer. Neither check needs a game or controller.

## License

I publish this kit under the [MIT license](LICENSE). Copy the clients and examples into your own mod,
change them and share it. Include the copyright and license notice with the files you use.
This license covers the kit. Rumblify itself, the games and their mod loaders have their own terms.

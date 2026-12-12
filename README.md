# Rumblify ModKit

**The official mod kit for [Rumblify: Controller Multi-Tool](https://store.steampowered.com/app/5627090/Rumblify/), the free Windows controller app on Steam.**

Players need Rumblify running to feel the effects. Your mod sends game events, and the app plays
them on the player's controller. Some effects require the optional Pro upgrade.

[View Rumblify on Steam](https://store.steampowered.com/app/5627090/Rumblify/) · [Controller support](#controllers) · [Free and Pro features](#free-pro-and-the-supporter-pack) · [Modding quickstart](#try-it-first)

Hi, I'm Raivy, the developer of Rumblify. I tried to make it as simple and plug & play as possible. Thanks!:)

Say you've found the moment it starts raining in your game. Tell Rumblify how hard it's raining and
I'll handle the rest in the app. A player with a DualSense can feel the drops through HD haptics.
Someone playing on an Xbox controller, a DUALSHOCK 4 or a budget pad can feel them through ordinary
rumble. You write the hook once.

You can do the same for trigger effects. Tell Rumblify what the player equipped or pick a preset.
The app handles the timing, the mix with the game's own vibration and the conversion for each controller.

I started out making trigger mods myself. I wanted the hard part to be finding that game event.
Once you've found it, copy [one client file](#whats-in-the-kit) and connect the callback.

[Download the kit](https://github.com/lunati228/Rumblify-ModKit/archive/refs/heads/main.zip) · [Try it first](#try-it-first) · [Hook it to your game](#hook-it-to-your-game) · [Pick a recipe](RECIPES.md) · [Browse trigger effects](EFFECTS.md) · [Rain and footsteps](haptics/README.md) · [What Rumblify does for players](#what-rumblify-does-for-players)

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

## What Rumblify does for players

[Rumblify](https://store.steampowered.com/app/5627090/Rumblify/) is a free controller app for Windows 10 and 11.
I wanted to sit on the couch with the controller I already had. Some games only recognized Xbox pads.
Others needed a cable for DualSense haptics, and the trigger motors on my Xbox controller stayed silent
over Bluetooth. Those are the problems I built Rumblify to solve.

It began as a small hobby project. I started out as a modder making trigger mods, and none of the controller apps I
tried felt right to me, so I built the one I wanted to use. I write the app. My girlfriend draws everything by hand, from the logo to the controller illustrations.

### Controllers

Rumblify works with Xbox One and Series controllers, the DualSense and DualSense Edge, the DUALSHOCK 4, the Switch Pro
controller, 8BitDo pads, the Flydigi Apex 3 to 6 Pro and most other controllers Windows recognizes, budget pads
included. Plug one in and Rumblify finds it, and games see only one controller.

#### DualSense and DualSense Edge

Games made for the DualSense, such as The Last of Us Part I, usually need a USB cable for their fine haptics. With
Rumblify they play their full haptics and adaptive triggers over Bluetooth, as if the cable were plugged in. That's
free, and so are the trigger effects you set yourself and one-click trigger mods. Pro adds Smart Triggers, the AI
haptics, your game's sound in the triggers and the game's own rumble in the triggers.

#### Xbox Wireless Controller (Xbox One and Series X|S)

Over Bluetooth, an Xbox controller's impulse triggers usually stay silent in PC games. With Pro, Rumblify drives the
trigger motors itself, over Bluetooth on Windows 10 and 11 with no cable or Xbox Wireless Adapter, and over USB too.
Games made for the DualSense play their adaptive trigger effects on the impulse triggers, converted by my own converter
engine, and their haptics come through as rumble. Smart Triggers, trigger mods and the effects you set yourself work
too, and the game's rumble or sound can play in the triggers.

On an Xbox controller, trigger effects are vibration in the trigger motors. They can't push back the way a DualSense
trigger does. Games that drive the impulse triggers themselves, like Forza Horizon, keep those effects on a cable or
the adapter, because Rumblify doesn't pass a game's own impulse trigger effects through over Bluetooth. The first Xbox
One controllers, sold before the Xbox One S, have no Bluetooth, so they get trigger effects over USB.

#### Flydigi Apex 3 to 6 Pro

With Pro, games made for the DualSense play their trigger effects on the Apex's triggers, converted automatically, and
their haptics can play through the grips. There's no profile to set up in another app. Smart Triggers,
trigger mods and your own effects work too. The Apex 3, 4 and 5 push back. The Apex 6 and 6 Pro vibrate.
Use the 2.4 GHz receiver or a USB cable for these effects.

On builds with Apex 6 routing, the Converter lets you send rain and footsteps to the grips, the triggers
or both. You can lower the background vibration while a trigger effect plays. The base model uses
ordinary grip rumble. On a Pro with verified linear grips, Rumblify can play stereo waveforms and
convert ordinary game rumble into haptics.

#### DUALSHOCK 4, Switch Pro, 8BitDo and budget pads

For free, games see the controller they want, and you get remapping, motion aiming on pads with a motion sensor,
deadzones, presets and the health check. Pro adds PS5 games' haptics as rumble and stick drift healing.

### Vibration from game sound, and the AI model

Many games ship with very basic rumble. For free, Rumblify turns your game's audio into vibration on any controller
with rumble motors. It follows everything you hear, music and voices included.

With Pro, a small AI model I trained myself listens for footsteps, impacts, explosions and engines in the game's sound.
Your controller vibrates for those and mostly leaves the music and voices out. Gunshots have their own switch, off
when you start. The model runs on your PC without an internet connection, and it only recognizes sounds and
generates nothing. It also works in games that have no rumble at all.

- In a stealth game on a DualSense, you feel footsteps and explosions while the soundtrack stays in the background.
- In a racing game with weak rumble on an Xbox controller, engines and crashes come through.
- On a budget pad in an older game with no rumble, the pad shakes on explosions.

### PS5 games' haptics on other controllers

Games made for the DualSense send detailed haptics that other controllers never feel. With Pro, Rumblify plays them as
rumble on a DUALSHOCK 4, an Xbox controller or another pad with rumble motors. For example, when a
game sends a rain effect, you can feel the drops even if the game only built that effect for PS5.
A DualSense keeps its full haptics for free.

### Trigger effects, Smart Triggers and trigger mods

On the Adaptive triggers page (Impulse triggers on an Xbox controller) you pick what drives the triggers, for example
the game and its mods, or effects you set yourself.

The 16 manual DualSense effects include Pistol Click, Bow Draw, Firm Wall and Automatic Fire. Pick the strength and, for the
effects that use them, where in the pull each one starts and ends, then line up the game's button press with the click
you feel. In a game that never had trigger support, Bow Draw makes the trigger harder to pull as you draw a bow. These
are free on a DualSense. Xbox controllers get 14 of them, and the Flydigi Apex gets its own version of each. In
games, those two need Pro.

Smart Triggers (Pro) need no mod and nothing set up per game. Shooter makes the aim trigger stiffer
and puts a click on the fire trigger while you aim. Racing makes the triggers heavier the harder you press. Both react
to your own pulls, so they also work in games that never supported adaptive triggers.

My six bundled trigger mods install in one click. Rumblify sets up the mod loader for Resident Evil 2,
3, 4, 7, Village and Requiem. You can repair or remove them from the same page.

The community catalog links to mods for Grand Theft Auto V, Red Dead Redemption 2, Cyberpunk 2077,
Skyrim Special Edition, Fallout 4, Forza Horizon 5, Assetto Corsa Competizione, BeamNG.drive and more.
Each author provides their own setup instructions. Trigger mods play for free on DualSense. On Xbox
and Flydigi Apex, my converter adapts the effects to those triggers as part of Pro.

### Your controller in more games, remapping and motion aiming

Many games accept only certain controllers, often only Xbox. Rumblify hides your real controller and shows games an
Xbox 360 controller, a DUALSHOCK 4 or a DualSense instead. Games that only support keyboard and mouse get a ready
layout, so you can play them from the couch.

You can remap buttons to keys, mouse buttons or scrolling, and use a stick as the mouse. Motion aiming works as mouse or
right stick, with smoothing and flick stick, on controllers with a motion sensor. You can also use
Rumblify with non-Steam games without adding them to your Steam library.

### Presets, deadzones and stick checks

Each controller keeps its own configuration. Reconnect it and Rumblify brings back the layout you used last time. There
are presets for button mapping, deadzones and triggers, with three slots free and eight in Pro. Deadzones and response curves
come with a live preview.

The free health check walks you through every button, stick, trigger, motor and motion sensor and shows live values.
You see each stick's range and how close it comes back to the center, how far each trigger travels, the motion
sensor's readings and the battery. For the motors and adaptive triggers, you confirm what you feel. If your camera
slowly turns on its own, the check shows which stick drifts and by how much.

A deadzone hides drift but dulls every direction. With Pro, stick drift healing removes only the drift the check
measured, so the rest of the stick keeps its full range.

### Everyday extras

Every setting is explained in plain words, with live drawings of your controller. Rumblify shows battery levels for
your controller and for Bluetooth headsets that report one. It sets the light bar color on controllers with an RGB
light and can turn a PlayStation controller off from the PC over Bluetooth. Ctrl+K finds any setting, you can switch
on controller navigation in the settings, and the app supports 31 interface languages. Pro adds gestures, so you can shake the
controller or set it down to press a button, and more themes.

### Free, Pro and the Supporter Pack

The app is free, and the features most people come for are in the free app. Pro is optional. It's where I put the
ideas I came up with myself, such as Xbox and Flydigi trigger effects, Smart Triggers, the AI model, PS5 games'
haptics on other controllers and stick drift healing. Pro is a one-time purchase with no subscription, and the Pro
features I add later are included. It needs no account and no online activation, and it works without Steam running.

You can try the Xbox and Flydigi trigger effects, Smart Triggers and PS5 games' haptics on other controllers in the
free app. Start the trial with its button. It plays 3 minutes at a time while Rumblify is the front window on its
Adaptive triggers or Converter page, then waits 3 minutes. If you buy Pro and it isn't for you, Steam's refund rules
apply.

Rumblify is made by just the two of us, and I also work a full-time job. The Supporter Pack is a way to say thanks and
help me spend more time on the app. It adds no features and doesn't include Pro. You get the hand-drawn Sketchbook
theme in light and dark.

### Limits and troubleshooting

- Rumblify can't add hardware a controller doesn't have. Motion aiming needs a motion sensor, vibration needs rumble
  motors, and trigger effects need trigger motors.
- Turn Steam Input off for games where you use the DualSense features.
- Some online games with anti-cheat block virtual controllers. Passthrough mode uses no virtual controller, so it may
  work there, but mods and features that need a virtual controller pause while it's on.
- On some third-party pads, extra buttons beyond a standard layout can't be remapped yet. The controller itself still
  works.
- A Flydigi Apex needs its 2.4 GHz receiver or a cable for vibration and trigger effects.
- Use 64-bit Windows 10 (version 2004 or newer) or Windows 11. The Drivers page helps you
  install the components your chosen virtual controller needs.
- You don't need a Rumblify account. The sound recognition model runs locally on your PC.
- If a mod's effects don't arrive, [CONNECTING.md](CONNECTING.md) lists what to check.

## License

I publish this kit under the [MIT license](LICENSE). Copy the clients and examples into your own mod,
change them and share it. Include the copyright and license notice with the files you use.
This license covers the kit. Rumblify itself, the games and their mod loaders have their own terms.

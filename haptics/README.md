# Rain and footsteps

Copy a [client](../README.md#whats-in-the-kit) into your mod. Connect the game's weather and local
footfall callbacks to the calls below. Rumblify creates the sensations, mixes them with game feedback
and handles the controller. The game script never needs a waveform, device ID or motor settings.

## Try it before connecting your game

With Rumblify open and game vibration enabled, run `python haptics/demo.py` from the ModKit folder.
The [demo](demo.py) sends two footsteps followed by light rain, heavier rain and a stop.
It uses short pauses to simulate events. In a game use callbacks so you never block the game thread.

## Python

```python
from rumblify_client import RumblifyClient

client = RumblifyClient("mygame")
client.send_hello("Weather and steps", "1.0")

def on_weather(rain_amount):
    if rain_amount > 0:
        client.set("rain", rain_amount)
    else:
        client.stop("rain")

def on_local_step(foot):
    client.play("footstep", side=foot)

def on_exit():
    client.stop("rain")
    client.close()
```

Pass a rain amount from 0 to 1. Call `on_weather` when it changes and once a second while it rains.
Use the game's update callback or timer. When it stops raining, send one stop. A missing update releases
rain after three seconds. A step ends by itself. Use `"left"`, `"right"` or `"both"` for the foot.

## C#, C++ and Lua

Use one client for both [triggers](../triggers/README.md) and haptics. Send hello once at startup
with a short, stable mod name. In Lua set `mod_name` in the client config and call `client:start()`.
Keep the name within 64 UTF-8 bytes for portability.

| Event | C# | C++ | REFramework Lua |
|---|---|---|---|
| Light rain | `client.Set("rain", 0.35)` | `client.set("rain", 0.35)` | `client:set("rain", 0.35)` |
| Left step | `client.Play("footstep", 0.6, "left")` | `client.play("footstep", 0.6, "left")` | `client:play("footstep", {side = "left", intensity = 0.6})` |
| Clear weather | `client.Stop("rain")` | `client.stop("rain")` | `client:stop("rain")` |

## If you feel nothing

1. Check that the client returned true. That confirms a local send only. Check the game ID and
   [connection](../CONNECTING.md). The file bridge watches a limited set of games.
2. Use a build that supports the [haptic message](../PROTOCOL.md#haptic). Enable the mod, a virtual
   controller, game vibration and converted game haptics. Check the converter intensity and access for your pad.
3. Try a step during a quiet moment. The game's own vibration takes priority. Rumblify renders the same cue as stereo
   haptics when a compatible output is ready, or as vibration on ordinary grip motors.

Run `python -B -m unittest discover -s clients/python -p test_haptics.py` from the ModKit folder
for offline packet examples. This uses a fake receiver and needs no controller.

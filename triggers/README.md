# Adaptive triggers

Copy one [client](../README.md#whats-in-the-kit) and use the same instance for every hook.
Only report local player events. You can also send [haptics](../haptics/README.md) with that instance.

## A pistol and an automatic rifle

These examples use Python. Replace each example call with the matching game callback.
Send a state when the equipment changes and once a second while the item stays equipped.

```python
from rumblify_client import RumblifyClient

client = RumblifyClient("mygame")
client.send_hello("My mod", "1.0")
client.send_state(weapon_type="handgun")        # Equipped a pistol
client.send_state(weapon_type="assault_rifle")  # Switched to an automatic rifle
client.send_castoff()                           # Put it away
```

Rumblify chooses the trigger feel for the current controller. If the game reports the loaded count and
capacity, include them in the state. Leave unknown values out. A real zero is different from an unknown count.

## A single preset

For a fixed effect, pick a [recipe](../RECIPES.md) or one [trigger preset](../EFFECTS.md).

```python
client.send_effect(right={"preset": "pistol_click"})
client.send_recipe("assault_rifle")
client.send_off()
```

These calls replace the previous trigger choice. Use one approach per active item. Release it on exit.
A trigger release leaves any rain from this mod alone.

## Other clients

With the client initialized, use the same [class names](../RECIPES.md) in each language.

| Client | Equip | Put away |
|---|---|---|
| C# | `client.SendState("handgun")` | `client.SendCastoff()` |
| C++ | `client.send_state("handgun")` | `client.send_castoff()` |
| REFramework Lua | `client:send_state({weapon_type = "handgun"})` | `client:send_castoff()` |

[Connection guide](../CONNECTING.md) · [Message reference](../PROTOCOL.md)

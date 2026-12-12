# Connecting your mod

If you use one of the [included clients](clients/), it builds the JSON and increments the sequence
number for you. Pick the transport your game allows. The controller doesn't affect that choice.

## Local UDP

Use UDP if the game lets your mod open a local socket. Copy the [Python](clients/python/rumblify_client.py),
[C#](clients/csharp/RumblifyClient.cs) or [C++17](clients/cpp/rumblify_client.hpp) file into your project.
The clients use the standard library or Windows networking. The C++ client links `ws2_32.lib`.

1. Start Rumblify before the mod. Choose a virtual PS5, PS4 or Xbox 360 controller.
2. Read the port from line one of `%LocalAppData%\Rumblify\udp_port.txt`. Ignore the other lines.
   The default is 49455. In Auto mode Rumblify can try up to 256 higher ports. Recheck after a restart.
3. Send one compact UTF-8 [message](PROTOCOL.md) per datagram to `127.0.0.1`, up to 4096 bytes.
   Use one client per mod. Announce it with `hello` before the first cue.
4. Send changes as they happen. Renew active trigger state and rain separately about once a second.
   Release triggers and stop rain on unload. A step ends by itself.

A successful send means the local socket accepted your message. UDP gives you no confirmation that
Rumblify received it. If you have an active game but feel nothing, try the [demo](haptics/demo.py)
during a quiet moment. Check Game vibration, the Converter's game haptics switch, intensity, controller
support and edition. For triggers, select **Game & mods**. Passthrough pauses mod output.

## REFramework Lua

The file bridge works only for these games when Rumblify's Mod System has located them.

| Game | ID |
|---|---|
| Resident Evil 2, 3 and 4 remakes | `re2`, `re3`, `re4` |
| Resident Evil 7 | `re7` |
| Resident Evil Village | `re8` |
| Resident Evil Requiem | `re9` |

Copy the [Lua client](clients/lua-reframework/rumblify_bridge.lua) into your mod. The
[example](examples/reframework-generic/RumblifyExample.lua) shows the folder layout. Set the ID to match
the game. Use a single bridge writer per game. Starting it opens a fresh file, so don't run a second
script against an existing mod's file. The client handles file rotation.

If the game isn't listed, use **Scan again** or locate its folder in Mod System. Check the game's
switch and look for complete lines in `reframework/data/Rumblify/bridge.jsonl`. Rumblify skips old
lines at startup. The reader also rejects linked paths. For other games use UDP if the loader allows it.

## Framework guide across games

For a C# game plugin, connect the client's methods to the loader's documented events. A C++ plugin
uses the same event names over UDP. REFramework Lua uses the file client in the games listed above.
For any loader, filter out other players' events, stop feedback in menus, and use supported offline
modding interfaces. Check the game's modding rules before distributing your work.

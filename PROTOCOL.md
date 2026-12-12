# Rumblify Mod API, protocol v1

Your mod tells Rumblify what happened. It can report game facts, pick a trigger preset or send a
haptic cue. Rumblify handles timing, trigger deadzones and controller output.

Status: contract for the 2026-12 build. Rumblify's own mods (the Resident Evil bundle) send game facts; community mods
may send facts with a public weapon class, or picks.

## Messages

Every message is one JSON object, UTF-8, at most 4096 bytes, with these fields:

| Field | Value |
|---|---|
| `protocol` | `"rumblify.modapi"` |
| `rumblify` | `1` (the whole number; `1.0` or `"1"` are refused) |
| `pkt` | `hello`, `state`, `event`, `effect`, `off` or `haptic` |
| `game` | the game's id: 1 to 32 characters, `a-z`, `0-9`, `-` (for example `re9`) |
| `seq` | a whole number 0 to 4294967295, new for every message (a repeat of the last one is dropped) |

Write every name in lower case. (Older mods that write an optional `state` field such as `is_aiming` in another case
are still accepted; the required fields and every v1 field must be lower case.) A field written twice is refused.

### `hello`: say who you are (once, on start)

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"hello","game":"re9","seq":0,"mod":"Rumblify Resident Evil Requiem","version":"1.0.0"}
```

`mod` (at most 64 characters) and `version` (at most 32), both required. Rumblify writes them to its log, so a bug
report shows which script ran.

### `state`: game facts, a full snapshot

Send it when the weapon, the ammo or aiming changes, **and again about once a second** (the heartbeat). Rumblify
releases a game's effect 15 seconds after its last valid trigger message.

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"state","game":"re9","seq":12,"weapon_id":"arm0101","weapon_type":"handgun","ammo":12,"ammo_max":15,"is_aiming":null}
```

| Field | Rule |
|---|---|
| `weapon_id` | the game's own weapon id (string of at most 64 characters, or number). This or `weapon_type` is required |
| `weapon_type` | a weapon class from the list below. Rumblify's own games may leave it out: Rumblify knows their weapon ids |
| `ammo` | rounds in the magazine now, as a whole number. Omit if unknown. Unknown ammo uses the weapon's normal fire effect |
| `ammo_max` | magazine size; `0` for weapons without ammo (knives). An empty gun (`ammo` 0, `ammo_max` above 0) gets the empty-gun click |
| `is_aiming` | `true`, `false` (the aim trigger rests) or `null` (unknown: the aim trigger is armed) |

When nothing is in hand, send the event `castoff` instead of a state.

### `event`: something just happened

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"event","game":"re9","seq":13,"event":"fire","ammo":11}
```

`event` is one of `fire`, `dryfire`, `fakefire`, `equip`, `castoff`. It may carry `weapon_id`, `weapon_type` and
`ammo` to refresh them; never `ammo_max` (only a state sets it). `castoff` releases this game's triggers.

### `effect`: pick an effect yourself (community mods)

Either a recipe for both triggers:

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"effect","game":"mygame","seq":20,"recipe":"shotgun"}
```

or one effect per trigger, with the same knobs a player has in Rumblify's Manual triggers:

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"effect","game":"mygame","seq":21,
 "left":{"preset":"soft_wall","strength":120,"start":2},
 "right":{"preset":"pistol_click","strength":150,"start":4,"end":6},
 "duration_ms":0}
```

| Field | Rule |
|---|---|
| `recipe` | a recipe name (below); sets both triggers. Not together with `left` or `right` |
| `left`, `right` | an object `{ "preset", "strength", "start", "end" }`; a side left out keeps its effect, `null` turns it off |
| `preset` | an effect id (below) |
| `strength` | 0 to 200, as the Manual slider (100 = normal); left out = 100 |
| `start`, `end` | positions 0 to 9 along the pull, as Manual's "Starts at" and "Ends at"; left out = the effect's own place. Each effect takes only some positions on each controller; Rumblify moves a value it can't take to the nearest one it can, as Manual's sliders do (an end before the start included) |
| `duration_ms` | 0 or left out = until the next message; 1 to 5000 = play that long, then go back |

### `off`: release

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"off","game":"mygame","seq":22}
```

### Haptic

A client sends a game fact. The app supplies the preset, timing and conversion.
Use the same `game` and `mod` as in hello. Each haptic packet carries its own nonblank mod name
(up to 64 characters). The name identifies the source within that game. It does not authenticate the sender.

```jsonl
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"haptic","game":"mygame","mod":"Weather","seq":23,"action":"set","cue":"rain","intensity":0.35}
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"haptic","game":"mygame","mod":"Weather","seq":24,"action":"play","cue":"footstep","side":"left","intensity":0.6}
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"haptic","game":"mygame","mod":"Weather","seq":25,"action":"stop","cue":"rain"}
```

Send each line separately. Use only these fields. `play` and `set` require a finite number from 0 to 1.
Only a footstep accepts `side`, one of `left`, `right` or `both` (default). A stop has no intensity or side.
Send rain once per second while active. It expires after three seconds without an update. Footsteps do
not renew rain. The app limits new steps to one per 120 ms and rain updates to one per 50 ms per sender.
Zero intensity and rain stops take effect immediately.

Increase the sequence on every send, wrapping to zero after 4294967295. Older or repeated haptic sequences
are dropped for the same game and mod until the sender expires. Haptic packets never keep a trigger alive.
Trigger `off` leaves rain alone. On exit send both releases if you use both features.
See the [examples](haptics/README.md) for output conditions.

## Weapon classes and recipes

A recipe is Rumblify's own tuned feel for a kind of weapon: the aim trigger, the fire trigger, the empty-gun click and
the light bar. Its numbers stay inside Rumblify and improve with updates.

`handgun`, `magnum`, `shotgun`, `smg`, `assault_rifle`, `sniper_rifle`, `bow`, `crossbow`, `launcher`, `flamethrower`,
`throwable`, `knife`, `heavy_melee`, `unarmed`.

## Effect ids

`off`, `soft_wall`, `medium_wall`, `firm_wall`, `full_rail`, `stepped`, `bow_draw`, `pistol_click`, `gamecube_click`,
`hair_trigger_click`, `two_stage_click`, `trigger_buzz`, `automatic_fire`, `machine_pulse`, `gallop_pulse`,
`fine_vibration`, `static_buzz`.

They are the effects of Rumblify's Manual triggers. The ids stay the same when their names in the app change.

## Getting messages to Rumblify

| Your mod can… | Send it this way |
|---|---|
| open a network socket (native DLL/ASI, Script Hook V, SKSE/F4SE/SFSE, BepInEx, MelonLoader, RED4ext, UE4SS C++, REFramework C++, C#, Python) | **UDP** to `127.0.0.1`, one message per datagram. The port is the number on the first line of `%LocalAppData%\Rumblify\udp_port.txt` (49455 when the file is missing). Works for any game |
| only write files in its own data folder (REFramework Lua in a catalog Resident Evil game) | **the file bridge**: append each message as one line to `Rumblify/bridge.jsonl` in that game's REFramework data folder |

### The file bridge

- **Supported games today:** Rumblify watches the file bridge only for the Resident Evil catalog games located by its Mod System (`re2`, `re3`, `re4`, `re7`, `re8`, `re9`). Community scripts for other REFramework games (such as Monster Hunter Wilds, Devil May Cry 5, or Street Fighter 6) or other sandboxed loaders (such as Cyber Engine Tweaks) are not watched through the file bridge yet; for other games, use a loader or native plugin that can send loopback UDP.
- REFramework: `io.open("Rumblify/bridge.jsonl", "ab")`, write the message and `"\n"`, close. REFramework maps the path
  into `reframework/data/` and creates the folder.
- When the script starts, open the file with `"wb"` instead (a new session), and do the same when it grows past
  256 KiB. Start with `hello` on startup or trigger rotation. A `haptic` packet already names its sender.
  When a cue causes rotation, write only the cue so rain cannot renew a stale trigger.
- One message per line, `\n` at the end, no line over 4096 bytes. Rumblify reads only complete lines and never replays
  lines written before it started.
- The `game` in every line must be the game whose folder holds the file.

## What a mod never sends

Effect bytes, trigger modes or parameters of any controller, controller types, deadzones, LED colours, tuning
numbers. Rumblify works out all of them.

# Rumblify ModKit: Trigger effects and knobs

Use an `effect` packet with `left` and/or `right` picks when you want a specific trigger feel instead of a weapon-class recipe (for example, brake/throttle pedals in a driving game, charging a spell, or a custom tool).

Every effect ID below matches an effect in Rumblify's Manual triggers. IDs stay stable even if Rumblify renames a display label in the app.
The descriptions below refer to triggers that can push back. On supported vibration triggers the app
translates each effect into a vibration pattern. Pads without trigger motors can still use [haptics](haptics/README.md).

## Effect IDs

### Off

| Effect ID | Feel | Typical use |
|---|---|---|
| `off` | Free trigger, no resistance or vibration. | Turning one trigger off explicitly. |

### Walls and resistance

| Effect ID | Feel | Typical use |
|---|---|---|
| `soft_wall` | Gentle resistance starting along the pull. | Light aim tension, light throttle. |
| `medium_wall` | Moderate steady resistance. | Standard rifle aim, braking pressure. |
| `firm_wall` | Heavy resistance pushing back on the finger. | Heavy weapons, cooking a grenade, stiff brake pedal. |
| `full_rail` | Strong continuous resistance across the travel. | Heavy melee swings, chainsaws, heavy machinery. |
| `stepped` | Notched, stepped resistance as you pull further. | Gear shifts, dial detents, mechanical levers. |
| `bow_draw` | Resistance that builds up and snaps free past the end point. | Bows, heavy revolvers, pump shotguns. |

### Clicks and breaks

| Effect ID | Feel | Typical use |
|---|---|---|
| `pistol_click` | Crisp single-stage trigger break. | Handguns, semi-auto rifles. |
| `gamecube_click` | Light travel into a firm late-pull click. | Heavy single-shot triggers, launchers, retro analog-plus-click feel. |
| `hair_trigger_click` | Quick, light break early in the pull. | Empty magazine click, rapid semi-auto, light switches. |
| `two_stage_click` | First soft click followed by a second deeper break. | Sniper rifles, dual-action triggers, half-pull aim plus full-pull fire. |

### Vibration and pulses

| Effect ID | Feel | Typical use |
|---|---|---|
| `trigger_buzz` | Punchy cyclic buzz while pulling past the start point. | SMGs, rapid-fire tools. |
| `automatic_fire` | Rhythmic automatic-fire kickback pulses. | Assault rifles, machine guns. |
| `machine_pulse` | Mechanical repeating pulse. | Heavy automatics, miniguns, power tools. |
| `gallop_pulse` | Distinct double-beat repeating rhythm. | Burst fire, engine rumble, heavy machinery. |
| `fine_vibration` | Smooth, high-frequency continuous vibration. | Flamethrowers, energy beams, road texture, charging spells. |
| `static_buzz` | Progressive steady buzz scaling with pull depth. | Throttle feedback, ABS slip, continuous tension cues. |

## Knobs and rules

Inside each `left` or `right` object:

| Field | Range | Default | Notes |
|---|---|---|---|
| `preset` | one of the 17 IDs above | required | Lower case only. Unknown IDs are ignored without changing active output. |
| `strength` | `0` to `200` | `100` | Matches Rumblify's Manual slider (`100` = normal, `200` = maximum). |
| `start` | `0` to `9` | preset default | Pull depth where the effect starts (`0` = top of travel, `9` = near bottom). |
| `end` | `0` to `9` | preset default | Pull depth where a bounded effect releases or clicks. |

Top-level fields on `effect`:

- Omitting `left` or `right` keeps whatever that trigger is already playing.
- Passing `"left": null` or `"right": null` turns that trigger off while leaving the other trigger alone.
- `duration_ms`: `0` or omitted holds until the next update (or the 15-second inactivity timeout); `1` to `5000` plays as a temporary overlay and then returns to the persistent trigger state.
- Position clamping: each effect supports a specific range of positions on each controller. If you pass a `start` or `end` outside what that effect supports (or `end < start`), Rumblify clamps it to the nearest valid position automatically.

## Examples

Set both triggers for a custom rifle:

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"effect","game":"mygame","seq":1,"left":{"preset":"soft_wall","strength":110,"start":2},"right":{"preset":"pistol_click","strength":150,"start":4,"end":6}}
```

Update only R2 while keeping L2 unchanged:

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"effect","game":"mygame","seq":2,"right":{"preset":"automatic_fire","strength":140}}
```

Turn L2 off while keeping R2 active:

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"effect","game":"mygame","seq":3,"left":null}
```

Play a brief 250 ms recoil pulse on R2, then revert automatically:

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"effect","game":"mygame","seq":4,"right":{"preset":"machine_pulse","strength":180},"duration_ms":250}
```

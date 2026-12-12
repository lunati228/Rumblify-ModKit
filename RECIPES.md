# Rumblify ModKit: Weapon classes and recipes

A recipe is Rumblify's tuned trigger configuration for a category of weapon. It sets both the aim trigger (L2/LT) and the fire trigger (R2/RT), applies an empty-magazine click automatically for firearms when `ammo` reaches `0` with `ammo_max > 0`, and adapts to DualSense, Xbox impulse triggers, and Flydigi Apex controllers automatically.

You can use these 14 names in two places:

- As `weapon_type` in a `state` or `event` packet (recommended when you track ammo and firing).
- As `recipe` in an `effect` packet (quickest way to set both triggers when you do not track ammo).

## The 14 recipes

| Name | Intended weapons | How it behaves | Empty-mag click |
|---|---|---|---|
| `handgun` | Semi-auto pistols, sidearms | Light aim resistance on L2; crisp semi-auto break on R2. | Yes |
| `magnum` | Heavy revolvers, hand cannons | Firm aim resistance on L2; heavy long-pull tension and snap on R2. | Yes |
| `shotgun` | Pump, lever, and tactical shotguns | Medium aim resistance on L2; heavy spring tension and crisp break on R2. | Yes |
| `smg` | Submachine guns, machine pistols | Light aim resistance on L2; rapid cyclic trigger buzz on R2. | Yes |
| `assault_rifle` | Carbines, battle rifles, automatic rifles | Medium aim resistance on L2; sustained automatic fire feedback on R2. | Yes |
| `sniper_rifle` | Bolt-action and marksman rifles | Medium aim resistance on L2; two-stage break on R2 for deliberate shots. | Yes |
| `bow` | Recurve and compound bows | Light draw support on L2; progressive draw resistance and release snap on R2. | Yes |
| `crossbow` | Crossbows, bolt throwers | Light aim resistance on L2; late-travel break on R2. | Yes |
| `launcher` | Rocket launchers, grenade launchers | Firm aim resistance on L2; deep heavy click on R2. | Yes |
| `flamethrower` | Flamethrowers, continuous beam/spray tools | Medium aim resistance on L2; steady vibration while held on R2. | Yes |
| `throwable` | Frag grenades, flashbangs, Molotovs, bottles | Weighted resistance on both L2 and R2 while holding or cooking a throw. | No |
| `knife` | Combat knives, daggers, light blades | Light resistance on L2 and R2 for parries and quick slashes. | No |
| `heavy_melee` | Hatchets, axes, chainsaws, sledgehammers | Medium guard resistance on L2; heavy rail resistance on R2 for strong swings. | No |
| `unarmed` | Bare hands, menus, cutscenes | Both triggers off. | No |

## Sending a recipe through `state` (facts)

Use `state` when your mod knows ammo and magazine size. Rumblify switches R2 to a light empty-gun click whenever `ammo` is `0` and `ammo_max` is greater than `0`. Leave both fields out if the game does not report them.

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"state","game":"mygame","seq":10,"weapon_type":"shotgun","ammo":6,"ammo_max":6,"is_aiming":null}
```

When the player fires the last round:

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"state","game":"mygame","seq":11,"weapon_type":"shotgun","ammo":0,"ammo_max":6,"is_aiming":null}
```

When the player puts the weapon away:

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"event","game":"mygame","seq":12,"event":"castoff"}
```

## Sending a recipe through `effect` (direct pick)

Use `effect` when you want a recipe directly without sending ammo snapshots. Do not combine `recipe` with `left` or `right` in the same packet.

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"effect","game":"mygame","seq":20,"recipe":"magnum"}
```

To play a recipe temporarily and return to the previous trigger state afterwards, include `duration_ms` (1 to 5000):

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"effect","game":"mygame","seq":21,"recipe":"launcher","duration_ms":400}
```

To release both triggers:

```json
{"protocol":"rumblify.modapi","rumblify":1,"pkt":"off","game":"mygame","seq":22}
```

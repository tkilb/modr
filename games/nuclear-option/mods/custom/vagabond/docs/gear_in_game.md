# Gear in game (owner, 2026-12-30: B, "no half assing")

Our parts become the game's own gear; a plugin plays the approved Blender motion where the game cannot.

## Done means
Parts in the game's `LandingGear` with matching pivots; the full staged sequence; contact points and travel matching our legs, with suspension,
steering and wheel spin; links and brace joined under compression and steering; breaking off with its own parts and doors; open doors over real wells;
flown and taxied in game.

## What the copied Vagrant gear has (read from `VTOLTrainer1_PLACEHOLDER.prefab`)
| | nose | each main |
|---|---|---|
| `attachedPart` | `cockpit_R` | `wingroot_RL` / `RR` |
| `suspensionTravel` | .53 | .6 |
| `springRate` / `dampingRate` | 200000 / 20000 | 400000 / 40000 |
| `wheelRadius` | .23 | .34 |
| `foldDegrees` | 95 | -94, plus `strutRotation` -90 and `hingeFoldMotion` z -.35 |
| `gearDoors` | 2, ±90 | 3 (75, 110, 55) |
| steering | lock 60 | none |

It also has `joints` (two-hinge IK, used for torque links), `movingParts` (a piece aimed at a target), `unsprung`, `axle`, `castPoint`, `bumpStop`.

## Export
`src/gear_export.py` writes `plugin/vagabond_gear.json`: 30 parts, their meshes and 101 poses from down to up. It runs at the end of `./build.sh`.

## To settle before tuning the suspension
- Travel: our main strut was checked to 20 cm of squeeze (tyre to post 12.7 mm there). The stock .6 m would collide.
- Nose steering: 60 degrees is free at standing height, 48 with the strut 4 cm shorter. Full lock under compression would clash.

## Stock gear positions against ours (game axes: x right, y up, z forward; stock from the prefab, ours worked from `src/*.py`, with `Forward` 1.71)
| | stock x, y, z | ours x, y, z |
|---|---|---|
| main hinge | ±1.24, .33, -1.54 | ±.84, -.48, -1.89 |
| main wheel centre (radius) | ±1.64, -1.36, -1.55 (.34) | ±1.53, -1.48, -1.89 (.368) |
| nose hinge | 0, -.49, 3.69 | 0, -.40, 5.11 |
| nose wheel centre (radius) | 0, -1.51, 3.69 (.23) | 0, -1.57, 5.11 (.28) |

Ground contact: stock -1.70 main, -1.74 nose; ours -1.85 both. The current `MoveGear` offsets are older than these.

## 0.18.0 (built 2026-12-30, not flown)
`MoveGear` puts the three legs at the positions above and hangs our legs and wheels on them (run `python3 -I tools/gear_bin.py` after `./build.sh`,
before the mod build). Still the Vagrant's: fold motion, suspension travel and steering limits. Doors are the static shut ones in the model mesh.
0.17.0 is kept in `good/`.

## 0.22.0 (built 2026-12-30, not flown)
The motion and doors are played by `tools/gear` (BepInEx plugin; `dotnet build tools/gear`, linked by `./mode.sh dev`): the hinge angle / 90 is the progress
along the Blender timeline. Build order: `./build.sh`, `python3 -I tools/gear_bin.py`, `dotnet build tools/gear`, then the mod.

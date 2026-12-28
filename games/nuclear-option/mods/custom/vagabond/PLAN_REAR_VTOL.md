# Rear VTOL vents and thrust: brief for a separate agent (Opus)

**Goal:** make the hover power look as big as it flies. Owner: "need to sell vtol power visually, the cute extra two
fans in the back wont convince most." The jet must stay better to fly than the Vortex.
**Stage:** wire mockups only, 2 or 3 options. No renders, no model or game changes until the owner picks one.

## Start here
- Work in `games/nuclear-option/mods/custom/vagabond`. Read `STATE.md` and `PLAN.md`.
- The model is built by `src/build.py` and `src/skin.py`; `tools/hinge_mockup.py` is an example wire mockup.
- Run a mockup: `blender -b out/vagabond.blend --python-exit-code 1 --python tools/rear_mockup.py`
- Another session has uncommitted work in this tree. Do not revert, restore or reformat it.

## It may reshape (all aft of y -6.35, behind the rear weapon bay)
- Side vents: `vent_door*`, `fan_duct_vent_*` (walls, roof, vanes) and their seals; now x .68 to .99, y -7.3 to -6.7
- Nozzles: `hood*`, `keel*`, `liner*`, `lip_hinge_*`, the paddle hinges, `fan_duct_throat*`
- The tail end of `body` and `nacelle*`, including the belly panel under the exits
- New parts for thrust: swivel ducts, extra vents, heat shields, exhaust effect outlines

## It must not touch
- Weapon bays and missiles, V fins and their pivots, wings (exception: the roll vents below)
- Anything forward of y -6.35: lift fan, cockpit, intakes, landing gear
- `unity/`, `tools/hud/`, `tools/probe/`, `mode.sh`, the flight model, anything in the game folder

## Style rules the owner has set
- Flush and stealthy, F-22 / F-35 / KR-67 angles; never boxy or F-117 facets
- Intakes and body shape stay as they are

## How it works
- Writes only new files: `tools/rear_mockup*.py` and drawings in `out/mockup/rear_*`
- Reads `out/vagabond.blend` and never saves it; does not run `./build.sh`
- Each option shows nozzles closed (flight) and down (hover), from the side, behind and below
- Says for each option: how it moves, what it would clip, and whether the nozzle exits move
  (the game's afterburner flames are placed at x .57, y -8.13, z -.07, see `unity/Editor/VagabondMod.cs`)
- No commits. No inspecting game DLLs.

## Round 1 result (2026-12-26): option C, massive belly vents
Wires: `out/mockup/rear_{all,today,a,b,c}.png` from `tools/rear_mockup.py`. The owner likes the massive vents of C.
- One vent per engine, about 1.0 m2 a side (was 0.19), full length doors; replaces the small side vents.
- The nozzles must close in a way that shows the power being diverted to the vents (owner).
- Wing vents for roll control (owner): one under each wing between the weapons, about x 3.45 to 4.0. The wing rule is lifted
  for the underside of that patch only. For looks; the real hover control stays as it is.

## Round 2 (wires, `tools/rear_mockup2.py`): the owner asked for all three ways to close the nozzles
- **N1 beak and blocker:** the duct floor swings up as a ramp, blocking the nozzle and opening the vent; the paddles bite shut.
- **N2 eyelids:** two curved shutters turn out of the top and bottom of the duct and meet in a saw-tooth seam.
- **N3 interlocking paddles:** new paddle tips whose teeth mesh when shut.
- Order: doors and vanes, then the duct is blocked, then the paddles shut and the vents light up.

## Picked (owner, 2026-12-26): N1, beak and blocker, and the wing roll vents
- Wires: `out/mockup/rear-nozzles/rear_n1.png` and `out/mockup/rear-nozzles/rear_wing.png`; the sizes are in `tools/rear_mockup2.py`.
- Built in the model as v80 (2026-12-27): `src/vents.py`, posed from `pose()` in `src/build.py`. Clip check 0 hits.
- Order on the way to the hover (fraction of the VTOL swing): doors and vanes 0 to .4, ramp and wing slats .35 to .7, paddles .65 to 1.
- v81 (2026-12-27), doors redone: the owner picked four narrow doors per engine (`rear_doors.png`, 1) and heat tiles (`rear_texture.png`, A).
  Doors are straight across and follow the belly along their length; door lines at x .353, .527 and .70 (the belly's lower corner).
  The skin moved by at most 22 mm to suit. `lip_plate*` slide out of the paddles from .75 to 1 of the swing.
- The old `liner*`, `fan_duct_throat*` and the rear of `nacelle*` are gone; `engine_duct_*` replaces them.
- Still to do in game: move the parts, put the hover flames at the vents (about x .57, y -7.2) and tie the slats to the stick.

# Vagabond: state (parked 2026-12-23)

## Goal
A rank 4 aircraft mod for Nuclear Option. Working name was "Super Vagrant"; now **Vagabond**.
Futuristic VTOL. The owner does not use Blender: all modelling is scripted, reviewed through renders.

## Design decisions (current; later ones replaced earlier ones)
- Front like the F-35: chined nose, one-piece canopy, two side intakes with bumps, **no central intake**. Should read narrow.
  (The Vagrant appealed because it takes after the F-35.)
- Vortex engines, swivel nozzle and lift fan, with the game's own VTOL movement.
- Ifrit-like wings, about 20% larger (done as span: 13.1 m), blended into the body at the front.
- Two Ifrit-style V fins, not four rear surfaces.
- Clean geometry: no gaps, no patched-together panels. No clipping in VTOL.

Dropped: an original low-poly shape, the Vagrant airframe with added details, Vagrant nozzles, Vortex tail fins.

## Where it stands
`src/build.py` makes a one-piece body, wings, fins and booms. From the game it takes only the Vortex's moving
engine parts, lift fan blades and landing gear. Clipping check: 0 hits (moving parts vs airframe, 21 steps).
`docs/overview.jpg` is the latest look. The owner has **not yet said whether it looks right**.

### Open items, in order
1. Vortex `nozzle_retractPanel` hangs below the tail in forward flight.
2. Jagged stair-step line along each side of the nose (cause not checked).
3. Rear nozzle sits very exposed between the booms; an F-35 has more body around it.
4. No cockpit interior or pilot, weapon bays, weapon pylons or gear doors.
5. Flat paint only: no UV map, textures or livery. Panel and light lines are thin 3D strips.
   Do UVs and textures after the shape is final.
6. Control surfaces are only drawn lines; they need to be separate parts. V fins must handle pitch and yaw.

### Then, into the game (none of this is started)
- BepInEx 5 + nikkorap's Blueprinter; Blueprinter Editor in **Unity 6000.3.28f1** (the game is native Linux here).
- References: github.com/IornMan1213/MiG29-NuclearOption (documents Linux building),
  github.com/baanish/F-204-Icarus-II, github.com/nikkorap/NOBlueprinter-Editor
- Gameplay, not yet agreed (proposals only): small internal bays, lower radar signature, better radar,
  more thrust, higher price and weight.
- Hit boxes, flight model and gear positions must match the new shape.

## Build
`./build.sh` (first run makes `.venv`, exports from the game into `stock/`, then renders into `out/`).

| File | Role |
|---|---|
| `src/build.py` | Body keys, booms, fins, door/bay cuts, VTOL pose, clip check, renders |
| `src/front.py` | Canopy, side intakes, bumps, nose light strip |
| `src/wing.py` | One-piece wing outline and thickness |
| `src/common.py`, `src/blender_tools.py` | Materials, lofting, studio lighting |
| `tools/extract.py` | Game meshes to `stock/*.pkl` |
| `tools/vortex_pose.py` | Vortex swivel positions (21 steps) to `stock/vortex_pose.pkl` |

## Facts worth keeping
- Blender axes: +X right, +Y nose, +Z up, metres. Unity (x, y, z) becomes (x, z, y); reverse triangle order.
- Game object names: `VTOLTrainer1` = VT-7 Vagrant, `Multirole1` = Ifrit, `SmallFighter1` = Vortex.
- Vortex swivel comes from its `SwivelDuctSystem` component: three bearings, nozzle vanes, retract panel,
  upper fan door (60 deg). Exhaust goes from straight aft to straight down (about 5 deg aft).
- The belly fan doors are not in that component; their 70 deg opening is our own choice.
- Nothing has been tested in the game. The clip check does not cover gear or the game's own parts against each other.

## Sharing
`stock/` and `out/*.blend` contain Shockfront's models: keep them out of git (already ignored). Before releasing
the mod, check what Shockfront and other modders allow for reused game parts.

## History
Earlier experiments (v1 to v10) are in `~/super-vagrant/`, outside this repo.

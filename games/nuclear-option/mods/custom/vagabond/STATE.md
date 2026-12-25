# Vagabond: state (2026-12-24)

## Goal
A rank 4 aircraft mod for Nuclear Option. Working name was "Super Vagrant"; now **Vagabond**.
Futuristic VTOL. The owner does not use Blender: all modelling is scripted, reviewed through renders.

## Design decisions (current; later ones replaced earlier ones)
- Front like the F-35: chined nose, one-piece canopy, two side intakes with bumps, **no central intake**. Should read narrow.
  (The Vagrant appealed because it takes after the F-35.)
- Vortex engines, swivel nozzle and lift fan, with the game's own VTOL movement.
- Ifrit-like wings, about 20% larger (done as span: 13.1 m, then narrowed to 12.0 m by squeezing the outer wing; rendered 2026-12-24, awaiting the owner's verdict), blended into the body at the front.
- Two Ifrit-style V fins, not four rear surfaces.
- Twin engines, for an F/A-18 / F-22 look (owner, 2026-12-24).
- Clean geometry: no gaps, no patched-together panels. No clipping in VTOL.

Dropped: an original low-poly shape, the Vagrant airframe with added details, Vagrant nozzles, Vortex tail fins.

Changes of 2026-12-24 (these replace the Vortex swivel nozzle above):
- Twin flat F-22-style nozzles of our own; two copies of the Vortex nozzle were rejected as looking copy-pasted.
- Ifrit weapon bay layout: front, rear and two side bays.
- Fuselage stretched 2.6 m behind the lift fan (about 17 m long) to fit the bays. It was 4.3 m (about 18.5 m), then shortened to look better.

## Where it stands (v37)
v37 (not committed): the lift fan duct's top rim showed through the deck beside the top door (owner spotted it). The rim now follows 6 cm under the skin, and the clip check covers the fan and duct against the body and fan doors when shut: 0 hits.

v36 (not committed, awaiting the owner's verdict): the lift fan doors (top and belly) and the side weapon bay doors have saw-tooth ends at 30 degrees (owner asked). The fan doors' ends both point forwards, because the front weapon bay is right behind them. Clip check: 0 hits.

v35 (not committed, awaiting the owner's verdict): six louvre vanes across the bottom of the lift fan duct, after the F-35B's vane box. They hang straight for lift; `pose(..., rev=1)` swings their lower edges 20 degrees forward to go backwards. The duct now reaches down to z -1.0 to carry their pivot pins. Clip check over the vane swing: 0 hits. Nothing drives `rev` in game yet. Side section of both positions: `out/mockup/fan_vanes.png` (not in git).

v34 (not committed, awaiting the owner's verdict): gear door ends point outwards at about 30 degrees, as on the Ifrit (the owner tried square and chose to keep teeth). The main door's inboard edge is straight, with one angled cut at the front, clear of the intake fairing. Both wells are tighter to the gear. The nose has one long door a side, open while the gear is down (owner: wants long doors; rejected the split pair and sliding doors as fake). The nose belly now stays level past the gear and rises to the tip in a near-straight line, after the F-35 (owner asked; shaped from memory of its profile, not traced; awaiting verdict). The belly line has its own curve (`BELLY` in build.py) after the owner spotted a wave: level from the nose gear aft, then one rise. All doors are 25 mm thick with bevelled inner rims. The main doors now start shutting at 93% of gear travel. The clip check now also sweeps the nose gear: 0 hits. The rear weapon bay's ends point outwards at the same angle (owner asked); the front bay's back edge runs parallel to it, its front end unchanged.
Open: the owner still sees a slight curve in the belly after the `BELLY` change (2026-12-24). Not yet located: the centre line is now monotone, so check the off-centre lower facet (0.72 of half width, depth from the same spline), the body's aft stations and the intake fairing's lower edge.
Next: the owner's verdict on the vanes. The segmented hood nozzles ("Next" in `PLAN.md`) are not started in the model. After that the fairing blend.
Owner's next shape item: merge the intake fairing's tail edge into the body, stealth style. Proposed (not yet agreed): its own blend pass after the other shape nitpicks, before textures and hit boxes.

v33 (not committed, shape awaiting the owner's verdict): the intake fairings' tails ease inboard along an S-curve behind the side bays, so the wheels and legs no longer go through them. The body skin buried in the wheel wells is cut away. The main wheel doors are shaped, not rectangular (the owner prefers that): the inner front corner curves along the fairing, and the trimmed strip stays as fixed skin. The doors now start shutting at 89% of gear travel (was 85%). The clip check sweeps the main gear against the airframe: 0 hits. Nearest clearances: wheel to door 32 mm, to fairing 31 mm, to the fixed strip 48 mm; door to fairing 32 mm.

v31: wing root is a long flat blend (blister gone), nose gear has a well and two doors, hump creases are set by hand. v31 committed (09ed7ed). v32 (committed on the owner's request): painted and ribbed gear wells, fin leading edges at wing sweep with angled tips, chevron ends on the belly bay, nose gear and main wheel doors, recessed cannon slot with muzzle; clip and gear checks pass. After that commit (2026-12-24): the main wheel doors' front inboard corner is cut at an angle, because it closed into the intake fairing; the well keeps its full size for the folded wheel. The clip check now also sweeps those doors against the airframe. (The door trim and the wheel passing through the fairing were fixed in v33.) Still simple: no struts or hydraulics in the wells, side bay door ends are straight. Proposed next, not yet agreed: an untextured in-game test flight.
Tail (owner: blended, tight, take notes from the KR-67, trapezoid nozzle flaps): body now widens into the rear deck (two engine humps, valley, pointed centre tail, shelves to the fin roots). v30 fixes what the owner agreed was wrong in v28: nozzle side walls, blunt tips, no hatched patch, booms folded into the walls, new hump hatches. Committed in v31.
Intakes: NO ledge, shelf or mini wing on top (owner has said this twice); v20 and v21 patched the separate duct (owner: gaps and awkward added parts; do it like the F-35). v22 rebuilds the intake as part of the body (owner: construction looks great). v23 tightens the mouth and runs the nose edge into the lip (owner: happy; committed as 936dada). v24 shades body, intakes and doors flat, which removed the nose zigzag and the streaks; carry that into the game export (hard normals).
Style direction (owner, 2026-12-24): a fine tune, not an overhaul. Modern stealth angles like the F-22, F-35 and KR-67, never F-117 facets; intakes in the Vagrant's sharp style. v16 did the body, nose and intakes (owner: perfect except the intakes). v17 gives the intakes the Vagrant's five-sided mouth and drops the top shelf, which the owner disliked (owner: mouth shape is right, but it looked detached). v18 fairs the ducts into the body; not yet judged. Still to restyle: door edges, fins.
Payload (agreed 2026-12-24): the Ifrit's loadout table, slightly weaker, with no nuclear options. Rear bay missiles 2 (AGM-68: 1), outer pylons 1 per wing, 27 mm cannon with 540 rounds. Otherwise as the Ifrit; side bays IRM-S2 only.
v14 shows it with the game's own rack meshes (13 missiles with Scythes). Line drawing only, not yet judged.
Since the version the owner liked (in `docs/overview.jpg`): about 16.8 m long to the fin tips (tail trimmed 0.9 m in v12), slim tail booms, the Vagrant's gear
(moved aft and out where the owner marked it) with flat-folding main wheels, and a deeper wing root to hold it.
Clip check: 0 hits. Folded gear is inside the skin. Internal loadout the owner wants: AAM-29 Scythe in the front bay (2 per side) and rear bay (1 per side), IRM-S2 only in the side bays (1 each). The real game meshes sit in the bays and are in the clip check. v13 has not been judged yet.
From the game come the lift fan blades (Vortex) and the landing gear (Vagrant).

### Open items
0. Planned: make the V fins all-moving like the Ifrit's; then ailerons and flaps. Then an early untextured flight test.
1. Gear: main wheel wells and doors added in v15 (not yet judged); nose gear got both in v31; painted and ribbed in v32. The fold motion is our own and untested in game. Copy the Vagrant's suspension values.
2. Nozzles: flaps are plain slabs.
3. Weapon bays: stores are placed by hand; no racks or hardpoints; reuse of Ifrit bay parts untested.
4. (Fixed in v24: the jagged line along the nose was smoothed normals; keep flat shading.)
5. Long bare middle of the body.
6. No cockpit interior or pilot.
7. Flat paint only: no UV map, textures or livery. Do these after the shape is final.
8. Control surfaces are only drawn lines; they need to be separate parts.

### Then, into the game (none of this is started)
- BepInEx 5 + nikkorap's Blueprinter; Blueprinter Editor in **Unity 6000.3.28f1** (the game is native Linux here).
- References: github.com/IornMan1213/MiG29-NuclearOption (documents Linux building),
  github.com/baanish/F-204-Icarus-II, github.com/nikkorap/NOBlueprinter-Editor
- Gameplay (agreed 2026-12-24): $115M base airframe cost (between the $90M Vortex and $126M Ifrit),
  clean RCS between the Vortex and Ifrit (~0.0015 m²), no Ifrit passive detection, no nuclear ordnance.
  Not yet agreed (proposals only): radar performance, thrust and weight.
- Hit boxes, flight model and gear positions must match the new shape.

## Build
`docs/renders/` holds the v37 renders, `docs/sheets/` the v30-v32 comparison sheets, `tools/scratch/` throwaway camera and debug scripts (paths need editing). `stock/*.pkl` (exported game models) and `docs/vagabond.blend` (v37 snapshot) are in git at the owner's request, so a build needs no game install.
Bump `VERSION` for each new design round; it is stamped on every image. `WIRE=1 ./build.sh` draws lines only.
`./build.sh` (first run makes `.venv`, exports from the game into `stock/`, then renders into `out/`).

| File | Role |
|---|---|
| `src/build.py` | Body keys, booms, fins, door/bay cuts, VTOL pose, clip check, renders |
| `src/front.py` | Canopy, side intakes, bumps, nose light strip |
| `src/wing.py` | One-piece wing outline and thickness |
| `src/common.py`, `src/blender_tools.py` | Materials, lofting, studio lighting |
| `tools/extract.py` | Game meshes to `stock/*.pkl` |
| `tools/vortex_pose.py` | Vortex swivel positions; no longer used by the build |

## Facts worth keeping
- Aircraft are looked up by prefab name; internal path ids shift when the game updates.
- On the desktop: `./build.sh "/mnt/gaming/SteamLibrary/steamapps/common/Nuclear Option"`.
- Blender axes: +X right, +Y nose, +Z up, metres. Unity (x, y, z) becomes (x, z, y); reverse triangle order.
- Game object names: `VTOLTrainer1` = VT-7 Vagrant, `Multirole1` = Ifrit, `SmallFighter1` = Vortex.
- Vortex swivel comes from its `SwivelDuctSystem` component: three bearings, nozzle vanes, retract panel,
  upper fan door (60 deg). Exhaust goes from straight aft to straight down (about 5 deg aft).
- The belly fan doors are not in that component; their 70 deg opening is our own choice.
- Nothing has been tested in the game. The clip check does not cover the game's own parts against each other.

## Sharing
`stock/` and `out/*.blend` contain Shockfront's models: keep them out of git (already ignored). Before releasing
the mod, check what Shockfront and other modders allow for reused game parts.

## History
Earlier experiments (v1 to v10) are in `~/super-vagrant/`, outside this repo.

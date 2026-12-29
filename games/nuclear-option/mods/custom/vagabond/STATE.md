# FS-53 Vagabond: state (2026-12-29)

## Goal
A rank 4 aircraft mod for Nuclear Option. Working name was "Super Vagrant"; now **FS-53 Vagabond**.
Why (owner, 2026-12-26): "I love the vagrant, I hate the vortex and feel forced to fly the ifrit. Ifrit feels too
good and I miss vtol."
Futuristic VTOL. The owner does not use Blender: all modelling is scripted, reviewed through renders.

## Design decisions (current; later ones replaced earlier ones)
- One seat, under the Vortex's own canopy, the exact game part (owner, 2026-12-25).
- Front like the F-35: chined nose, one-piece canopy, two side intakes with bumps, **no central intake**. Should read narrow.
  (The Vagrant appealed because it takes after the F-35.)
- Vortex engines, swivel nozzle and lift fan, with the game's own VTOL movement.
- Ifrit-like wings, about 20% larger (done as span: 13.1 m, then narrowed to 12.0 m by squeezing the outer wing; rendered 2026-12-24, awaiting the owner's verdict), blended into the body at the front.
- Two Ifrit-style V fins, not four rear surfaces.
- Twin engines, for an F/A-18 / F-22 look (owner, 2026-12-24).
- Clean geometry: no gaps, no patched-together panels. No clipping in VTOL.
- Weapon bay doors no longer have to be dead flat (owner, 2026-12-27: "too boring and fake looking"). This replaces the
  v62 rule in `PLAN.md`; the doors may follow a sculpted belly.
- Belly: option A2, creased twin bulges along the bay doors (owner locked it in, 2026-12-27; wires in
  `tools/belly_a_mockup.py`). Built in v82; v83 blends it into the trunks and vents (option B2, "stronger", picked by the owner
  2026-12-27 from `tools/belly_blend_mockup.py`). Owner on v83: "looks great! I love it".
- **Belly since v84: "B3T"** (owner, 2026-12-28: "B3T please looks great"), which replaces the creased one above. Flat floor, one crisp line a
  side, deepest behind the intakes, one run into the nozzles. Built in `src/belly.py`; picked from `tools/belly_smooth_mockup.py`.
  Nozzles did not move. The gear stands 10 cm taller (`GROUND` -2.07); the game's gear in `unity/Editor/VagabondMod.cs` is not refitted to that yet.
- Main gear folds outward, F-22 style (owner, 2026-12-27). It may cross the wing joint: the gear breaks off with wing
  damage. This replaces the forward fold and the Vagrant gear test in `PLAN.md`.
- Gear details (owner, 2026-12-27): the big outer door recloses with the gear down (the real F-22's stays open); the
  lower panel is fixed to the leg, as on the F-22, with a small body door left open for the strut arm
  (`tools/gear_legpanel_mockup.py`; owner: "much better"); wheels are the game's own, FS-12 Revoker mains at
  about 87% and A-19 Brawler nose at about 77%. Not checked in game: door order, strut extension in flight.
- Nose gear look (owner, 2026-12-27: "perfect"): trimmed B in `tools/nose_gear_tough_mockup.py`: heavy fork, 56 x 18 cm
  tyre, mud guard, one drag brace, leg slimmer than the mains, nose doors 115 degrees (up from 98).
  Rough roads, not bare ground; never beefier than the mains. Built in the model (nose wheel at 85%), not in game. Nose spring x1.3 and damper x1.6 are in
  `unity/Editor/VagabondMod.cs`, not compiled or flown.
- Gear retraction motion approved (owner, 2026-12-27). Built in the model, not in game: mains, nose, wells and doors;
  clip check 0 hits. Open defects and render paths are at the top of `PLAN.md`.
- Main gear reshaped (owner, 2026-12-28): body-hinged side fold, see the top of `PLAN.md`. Replaces the gear details above.

Dropped: an original low-poly shape, the Vagrant airframe with added details, Vagrant nozzles, Vortex tail fins.

Changes of 2026-12-24 (these replace the Vortex swivel nozzle above):
- Twin flat F-22-style nozzles of our own; two copies of the Vortex nozzle were rejected as looking copy-pasted.
- Ifrit weapon bay layout: front, rear and two side bays.
- Fuselage stretched 2.6 m behind the lift fan (about 17 m long) to fit the bays. It was 4.3 m (about 18.5 m), then shortened to look better.

## Flight model and cockpit (0.16.0, built 2026-12-26, not flown)
Owner's target: **as easy to fly as the VT-7 Vagrant, as fast and capable as the FS-12 Revoker**. `Tune` in
`unity/Editor/VagabondMod.cs` grows the Vagrant's numbers: empty 13 t, fuel 6 t, max 22 t, wing area 85, dry
(200 kN, no afterburner), drag x1.4, 9 g, alpha limit 20, the Revoker's altitude thrust curve.
Owner asked for the Vortex cockpit: panel, screen, controls, seat and pilot are swapped in (`VortexCockpit`), and
`src/poc_mesh.py` cuts the skin from under the canopy in the game mesh. 0.4.0 had the pilot's eye inside the skin.
0.6.0 put the Vortex's turbojet in for an afterburner and broke the hover control jets ("Couldn't find engine
interface", `ReactionControlSystem` errors), so 0.7.0 keeps the Vagrant's turbofan. An afterburner would need a plugin.
Nozzle control works (owner). The gauge read 0 because the cockpit HUD was still the Vagrant's (fixed in 0.9.0, not
confirmed). The canopy opens from a front hinge as the Vortex's (owner: good). 0.10.0 moves the gear to the model's
mounts; the main legs are 3.95 m further aft while the weight is still the Vagrant's, so a rolling takeoff may not
rotate. The model's gear doors are exported shut, so lowered legs pass through them.
Owner on 0.10.0: gauge moves, hover is great, gear fixed; tips when taxiing. 0.11.0 adds two 10 kN burners driven by
a 1 N copy of the Vortex's turbojet beside the turbofan (`AddAfterburners`, not flown; a copy of 0.10.0 is in
`~/.local/share/unity/nuclear-option/good/`). Tipping, estimated: with the mains aft, the sideways margin at the centre
of mass fell from about 1.2 m to 0.86 m.
0.12.0: gear test positions and weight balance (see PLAN.md); 0.10.0 and 0.11.0 are kept in the same `good/`.
Owner on 0.12.0: super stable ("I could drift"), park and hover great, cockpit good; weapons are out of scope for now.
0.13.0 (not flown): the Vortex's throttle gauge (MIL and AFTERBURNER) on both HUDs, nozzle gauges never fade, and
`tools/hud` (`dotnet build tools/hud -c Release`, a BepInEx plugin the mod now needs) hides them at 0 degrees.
Still to do: nozzle thrust vectoring, afterburner flames that follow the nozzles, tuning from a test flight.
`./mode.sh dev|play` switches between testing and playing with friends.

## Hover vents (v80, doors redone in v81, 2026-12-27, model only)
Big belly vents, duct ramps, closing nozzles and wing roll vents (`src/vents.py`), awaiting the owner's verdict; see
`PLAN_REAR_VTOL.md`. They replace the small side vents described below. Nothing of it moves in game yet.
v81: four narrow doors per engine, straight across, with heat tiles inside and under the ramp, and plates that slide out into the
nozzle corners. With the in-game wheels the doors touch the ground at 12.3 degrees nose up (v80: 8.4). Clip check 0 hits.

## Where it stands (v87)
v87 (2026-12-29): the wing and body join runs straight under the main gear doors (`straighten_join` in `src/main_wells.py`; skin moved up to about
13 mm, fading out 18 cm either side), so the lowered side door's long edge is no longer wavy. No corner is trimmed on the outer face (1.5 mm gap
all round); only the back edge draws in 4 mm at the corners (`RELIEF`). The break in the strip for the leg's post is 13 cm (was 16). Clip check 0 hits.
Committed at the owner's request. The wavy edge listed as open below is this fix.

v86 (2026-12-29): the main gear doors are mockup B of `tools/gear_f22_cutout_mockup.py` with the middle line on the wing and body join
(owner approved the wire: "LGTM, please build"). This replaces the door outlines described under "Design decisions" and in `PLAN.md`.
Full build: clip check 0 hits, folded gear 0 points outside. Model only, not in game. Details at the end of `HANDOFF_B3T.md`.
Open: the lowered side door's long edge is slightly wavy; door inner faces and main wells have no ribs; `MoveGear` in
`unity/Editor/VagabondMod.cs` is not refitted to the taller gear; the bay doors' curved hinge edges are unconfirmed.

## Earlier (v83)
v83 (2026-12-27): belly blend B2 built (`sculpt()`, `belly_z_at()` and the tables above them in `src/build.py`). The ridges run from the
nose gear through both bays and fork at the bays' joint into the seams of the two inner vent doors; the trunks slope to one straight line
a side, so the flat strip beside the hinges is gone; the trough carries on aft and its bottom turns round behind the rear bay. The bay
doors' hinge edges have not moved. Vent doors redrawn: front ends parallel to the wing's leading edge, aft ends to its trailing edge; the innermost
one opens 78 degrees on a hinge 10 mm lower (`src/vents.py`). The rear bay's centre seam opens by up to 3.3 mm more a side at its aft
end, or the doors would cut each other. Open bay doors clear the ground by 18 cm (17 cm in the wire tool); open vent doors touch at 11.9
degrees nose up. Clip check 0 hits. Landing gear and tiles unchanged. Model only, not in game. Image: `out/mockup/belly/v83_belly.png`.
v82 (2026-12-27): belly A2 built (`sculpt()` and `BULGE` in `src/build.py`, before the openings are cut, so doors, seals and
bay walls follow). Centre line up 4.5 cm, a crease along each door down 5 cm, fading out over the nose doors and the rear bay's
aft end; hinge edges, trunks, side bays and vents unchanged. Open bay doors clear the ground by 18 cm. Door backs lean
2 to 4 mm at the centre seam so the pairs no longer touch; the clip check now covers each pair. Model only; the landing gear is still the old one.
Full build: clip check 0 hits, gear fold check 0 points outside, no open edges. Nothing since 0.3.1 is in the
installed mod or tested in game; `docs/` renders and `.blend` are old. The owner reviews `out/vagabond.blend` in Blender
(File > Revert after a build). Details per version in `PLAN.md`, which also holds the stealth weak-spot todo.

Since v63:
- Fuselage lofted as one skin from spine to belly (`src/skin.py`, v71); wings and fins stay separate parts.
- The canopy is the Vortex's exact part; the spine and nose rise to meet it (v75).
- Doors (v77): the same 3 mm gap all round, dark seals behind (`fit_door`), hinges along each door's own edge (`hinge_line`).
  Rule from the owner: contact is fine, visible clipping is not. Inside, some door parts touch by up to about 5 mm partway open.
- The cyan light strips along the nose are gone (owner, v77).
- The divider between the nozzles ends flush with the fins, with faceted sides and a thin cut-corner end (v79).
- Hover vents, duct ramps, closing nozzles and roll vents (v80), vent doors redone with heat tiles (v81); see above.

Parked by the owner (2026-12-27): brighter vent door tiles, in `PLAN.md`.

Waiting on the owner: whether the V fins should move in game (recommended: yes, with a small notch at each fin root's front corner).
Next after that: split the fuselage into nose, middle and tail for destructible parts.
Hover vents: about 1.0 m2 a side under the engines, plus a 0.41 m2 roll vent under each wing.

Since v38, in the model:
- Exhausts: KR-67-style hood and keel paddles with hinge fairings flush to the body; side vents with diamond doors.
- Rear bay shortened so its doors stay flat (`iron()` levels the bays; since v82 the bulges are added on top).
- Nose built from the `RADOME` table after the F-35, shorter canopy, F-35-style diverterless intakes and bumps.
- Wing root blend (`ROOT_EDGE`, `cheek_ring`).
- Belly: rounded ramp up to the exits, centre valley (`DIMPLE_*`), tail panel welded into `body`.

Open: gun port door.

## Earlier (v38)
v38 (2026-12-25, owner: "I like it"): new lobster nozzle on the model, 0.56 x 0.30 m exits, fixed lips with nested plates top and bottom, one horizontal wedge vane per exit; hoods, flaps and vertical vanes removed. Details in `PLAN.md`. Clip check 0 hits (the fixed top lips join the deck and are excluded). Not in the installed mod; `docs/` renders and `.blend` are older.
The tail underside was then cleaned up (one sloped panel, straight fin fairings; clip check 0 hits) and committed at the owner's request and merged into `main` and pushed on 2026-12-25 with the fin seats. On another machine: pull, then `./build.sh`.
Then fin roots now sit on a flat seat on each fairing, ready to pivot (clip check 0 hits, awaiting the owner's verdict); fin size confirmed fine by the owner.
Open: the owner has not said whether the cleanup is good enough; the centre wall still ends in a point between the nozzles (could be shortened or removed); a thin bright seam remains further forward on the belly. `./build.sh` has not been rerun since v37, so the stills in `out/` are old. The animated review file is `out/nozzle_anim/vagabond_animated.blend` (not in git; made by a throwaway script that keyframes `pose()`). The owner asked for an animated full aircraft in Blender to review motion, not only stills.
Shell changes of 2026-12-25, in the model but not in the installed mod (0.3.1): short belly slope into engines lowered 25 cm (owner: "I love it"), Scythes kept with both belly bay loads moved forward, even 10 cm door seam gaps, offset hinge line on the nose gear doors, lobster-tail hoods, hinged trapezoid vectoring flaps and lower, narrower exits (0.70 x 0.34 m), fairings carrying the fin roots aft. Details in `PLAN.md`; `docs/vagabond.blend` and `docs/renders/` are still v37 from before these.
First separate aircraft entry (2026-12-24; 0.1.0 listed, bought and spawned in game, but the nozzle gauges errored every frame; 0.1.1 gave it its own screen, HUD and parameters; with no paint schemes its Fly button failed, so 0.1.2 carries a flat grey scheme per faction and spawns as FS-53 in grey, with no in-game errors beyond the game's own boot-title one; the cockpit screens are blank and the nozzle readout stays at 0, unlike the VT-7: the owner deferred this and will use the Vortex cockpit later. 0.2.0 then puts our model on it (from `plugin/vagabond.mesh`, so run `./build.sh` first; URP Lit materials, Vagrant airframe renderers off). In 0.2.0 the model was never saved into the prefab, so only the airframe vanished; 0.2.1 fixes that and shows our model (with inside-out parts, a missing intake housing and a stray box, fixed in 0.2.2, which the owner reports looks fixed in game) in the hangar as its own FS-53, the stock VT-7 unchanged. Still to do: gear and weapon positions, cockpit, paint, VTOL): `unity/Editor/VagabondMod.cs` copies the VT-7 Vagrant as "FS-53 Vagabond" (same model, stats and cost) and builds `~/.local/share/unity/nuclear-option/build/FS-53 Vagabond_0.2.2.nobp`. Build: copy `unity/Editor/*.cs` into the project, run `-executeMethod VagabondSetup.BuildMod`. It needs the Blueprinter plugin in the game.
Blueprinter tooling (2026-12-24), outside the repo in `~/.local/share/unity/nuclear-option/` (owner: nothing in the root of home): `rip/` (AssetRipper 2.0.0 export, 5.7 GB), `NOBlueprinter-Editor/` (package source), `project/Blueprinter-Editor-0.35/` (Unity project, set up: 16 aircraft indexed, `_donotship` built). Editor 6000.3.28f1 in `~/.local/share/unity/editors/`, via the `unity` CLI. Setup steps are scripted in `unity/Editor/VagabondSetup.cs` (copy into the project's `Assets/Editor/`; run without `-quit`, see its header). Installed game: 0.35.4.
0.3.0 (2026-12-25, built, not yet seen in game): single seat. The Vagrant's rear seat, crew member and rear canopy are switched off; its front canopy wears the Vortex's glass and frame, seated 0.21 m below their place in the model (`src/front.py`; the mod uses the matching position). The cockpit inside is still the Vagrant's.
Flown by the owner ("not bad all things considered"): a black hoop behind the canopy was the Vagrant's rear cockpit interior, switched off in 0.3.1. Still showing: the tops of the Vagrant's main gear struts through the wing roots (goes with the gear work).
Next (owner, 2026-12-25): see `PLAN.md` for the order of work: rear shape, then F-35-style blending of the whole airframe, then cuts and fit, then detail.

Handoff to the laptop (2026-12-25): next is the thin dark slot under each nozzle. Run `./build.sh` after pulling; `out/` (renders, nozzle animation, earlier nozzle versions) stays on the desktop. The GitHub repo moved to `git@github.com:tkilb/modr.git`; an older clone needs `git remote set-url origin git@github.com:tkilb/modr.git`.
Earlier plan (owner, 2026-12-24): a separate "FS-53 Vagabond" aircraft entry through the Blueprinter Editor; no VTOL work yet. First a renamed, unchanged Vagrant in the hangar, then our model, then gear and weapon points. The owner allowed AssetRipper and the editor's game-assembly import for this project only (an exception to the repo's DLL rule); do not read the exported code. Linux support of the editor is unverified.
In-game proof of concept (2026-12-24, flown: no crash, our model in dark grey with the Vagrant airframe hidden; weapons and gear still sit where the Vagrant has them): `plugin/` draws the model over every VT-7 Vagrant; flight model, hit boxes, gear and weapons stay the Vagrant's. The owner chose this over Blueprinter for now. `./build.sh` writes `plugin/vagabond.mesh` (`src/poc_mesh.py`), `dotnet build plugin/Source -c Release` builds the DLL; deploy by linking `plugin/` into `BepInEx/plugins/`. Not `modr apply`: it would also deploy every other enabled mod.
v37 (not committed): the lift fan duct's top rim showed through the deck beside the top door (owner spotted it). The rim now follows 6 cm under the skin, and the clip check covers the fan and duct against the body and fan doors when shut: 0 hits.

v36 (not committed, awaiting the owner's verdict): the lift fan doors (top and belly) and the side weapon bay doors have saw-tooth ends at 30 degrees (owner asked). The fan doors' ends both point forwards, because the front weapon bay is right behind them. Clip check: 0 hits.

v35 (not committed, awaiting the owner's verdict): six louvre vanes across the bottom of the lift fan duct, after the F-35B's vane box. They hang straight for lift; `pose(..., rev=1)` swings their lower edges 20 degrees forward to go backwards. The duct now reaches down to z -1.0 to carry their pivot pins. Clip check over the vane swing: 0 hits. Nothing drives `rev` in game yet. Side section of both positions: `out/mockup/wing-intakes/fan_vanes.png` (not in git).

v34 (not committed, awaiting the owner's verdict): gear door ends point outwards at about 30 degrees, as on the Ifrit (the owner tried square and chose to keep teeth). The main door's inboard edge is straight, with one angled cut at the front, clear of the intake fairing. Both wells are tighter to the gear. The nose has one long door a side, open while the gear is down (owner: wants long doors; rejected the split pair and sliding doors as fake). The nose belly now stays level past the gear and rises to the tip in a near-straight line, after the F-35 (owner asked; shaped from memory of its profile, not traced; awaiting verdict). The belly line has its own curve (`BELLY` in build.py) after the owner spotted a wave: level from the nose gear aft, then one rise. All doors are 25 mm thick with bevelled inner rims. The main doors now start shutting at 93% of gear travel. The clip check now also sweeps the nose gear: 0 hits. The rear weapon bay's ends point outwards at the same angle (owner asked); the front bay's back edge runs parallel to it, its front end unchanged.
Open: the owner still sees a slight curve in the belly after the `BELLY` change (2026-12-24). Not yet located: the centre line is now monotone, so check the off-centre lower facet (0.72 of half width, depth from the same spline), the body's aft stations and the intake fairing's lower edge.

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
2. Nozzles: lobster-tail hoods and vectoring flaps built 2026-12-25; the owner likes the motion and is refining. Not animated in game.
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
| `src/front.py` | Canopy (the Vortex's, from `stock/`), side intakes, bumps |
| `src/skin.py` | The one-piece fuselage skin, intake lips, cannon, tail divider |
| `src/vents.py` | Hover vents and their doors, duct ramps, nozzle corner plates, roll vents |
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
- The belly fan doors are not in that component; their 63 deg opening is our own choice.
- Nothing has been tested in the game. The clip check does not cover the game's own parts against each other.

## Sharing
`stock/` and `out/*.blend` contain Shockfront's models: keep them out of git (already ignored). Before releasing
the mod, check what Shockfront and other modders allow for reused game parts.

## History
Earlier experiments (v1 to v10) are in `~/super-vagrant/`, outside this repo.

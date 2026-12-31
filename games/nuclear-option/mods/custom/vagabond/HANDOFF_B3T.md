# Handoff: B3T belly (2026-12-28)

## State at 2026-12-30 19:50 (read this first)
- Deployed in `dev` mode: model v109, mod 0.29.0, gear plugin 0.4.0. Nose gear and its doors seen working in game by the owner
  (at 0.27.0); hover doors, body-paint gear doors, wheel hold and the v108 surface fixes are NOT yet seen in game.
- Game build: `./build.sh`, `python3 -I tools/gear_bin.py`, `dotnet build tools/gear`, copy `unity/Editor/*.cs` into the Blueprinter
  project's `Assets/Editor`, run Unity batchmode `VagabondSetup.BuildMod` (no `-quit`), `./mode.sh dev`. See `docs/gear_in_game.md`.
- Owner to judge: hover doors in game; the ridge under the side bay (v108, skin up to 59 mm higher).
- Open: roll vent slats do not follow the stick in game; no lift fan rotor in the game model; gear suspension, steering limits and
  damage are stock; splitting the model into the game's parts waits until the geometry is polished.
- Decided: gear and bay positions stay; unequal seam gaps between belly doors stay (a matching nose seam clashed with the fan doors).

## v92: all-moving V fins (owner picked A from `out/mockup/tail/wire_anim_fins.gif`, 2026-12-30)
- Root straight at u -.11, lower front corner cut at 45 degrees from y -6.30, on a low plinth (`finbase1` / `finbase-1`); this replaces the floating front
  corner. Code: end of the fin section in `src/skin.py`; `FIN_ROOT`, `FIN_CUT_Y`, `FIN_PIVOT_Y` in `src/build.py`.
- Build: CLIP hits 0; fin swing clear at 20, 30 and 40 degrees (new `MESH fin swing` lines). Close-up `out/fin_root_v92.png`; v91 in `out/v91/`.
- Travel in the mock: pitch 20, yaw 10 (proposal). Not in game: the fins still need exporting as parts with pivots (`docs/animation_and_flight_controls.md`).

## v93: dent ahead of the fin plinth removed (owner, 2026-12-30)
- The skin was flattened for the old full-length fin root. It now eases down over a long stretch (`skin_top` in `src/skin.py`, the `tucked` pass in
  `src/build.py`). CLIP hits 0, fin swing clear to 40. Compare `out/dent_v93.png`; v92 in `out/v92/`. Owner has not judged it yet.

## v94: ripples ahead of the fin plinths smoothed (owner, 2026-12-30)
- `_relax()` in `src/skin.py`, a shrink and swell smoothing in an oval at x 1.18, y -5.80; moves at most 19 mm. CLIP hits 0, fin swing clear to 40.
  Compare `out/ripples_v94.png`; v93 in `out/v93/`. The broad diagonal trough under the plinth tip is kept. Owner has not judged it yet.

## v95: crease beside the hatch and dent under the wing root (owner, 2026-12-30)
- Upper skin: the shelf dived to the fin's seat within about half a metre, then flattened. `_fair()` in `src/skin.py` replaces `_relax()`: between hatch,
  wing root and plinth the heights are laid anew as one bent sheet; at most 75 mm. The plinth fronts sit up to 30 mm differently as they follow the skin.
- Lower side: the side face's top edge turned sharply at y -5.45. It now starts its curve at y -4.70 (`RUN_A`).
- CLIP hits 0, fin swing clear to 40, folded gear 0 points outside. Compare `out/wrinkle_v95.png`; v94 in `out/v94/`. Owner has not judged it yet.

## v96: light patch under the trailing edge fillet (owner, 2026-12-30)
- The wing root's underside folded where the trailing edge starts to curve (y -5.9), and met the wing about 4 degrees off. `under_z()` in `src/skin.py`
  leaves the wing level and averages the fold out fore and aft; the edges stay put. At most 10 mm, body only.
- CLIP hits 0, fin swing clear to 40, folded gear 0 points outside. Compare `out/underside_v96.png`; v95 in `out/v95/`. Owner has not judged it yet.

## v97: banding gone, one skin (owner, 2026-12-30)
- `one_a_fan()` in `src/belly.py`: the side face stripes were edges Blender marked sharp because of the custom normals. A slight smudge remains low aft.
- Owner: split into game parts only after the shape is polished. `one_skin()` at the end of `src/build.py` joins the wings to the body in the saved model
  and exports; the build's checks and smoothing passes still run on the split shapes. Compare `out/oneskin_v97.png`; v96 in `out/v96/`.
- The gear export now runs in the build (`docs/gear_in_game.md`).

## v98: creases at the wing root (owner, 2026-12-30)
- Cause: welding left both flat rib walls inside the model, so the two skins stayed apart along the rib, with sharp edges and split normals.
- `one_skin()` in `src/build.py` now removes the walls, welds, and gives the rib points one normal per smooth fan. CLIP hits 0, fin swing clear to 40,
  folded gear 0 points outside. Compare `out/root_v98.png`; v97 in `out/v97/`. A small smudge remains where the leading edge turns into the body.

## v99: five creases (owner's screenshots 10 to 14, 2026-12-30)
- 10, 11: behind the *leading* edge's corner the underside climbed 60 mm just inside the rib and flattened at it. `_level()` in `src/skin.py` lays root and
  wing there as one bent sheet; at most 30 mm.
- 12: `one_skin()` welded all rib points within 6 mm, which fused the thin leading edge's top and bottom. It now pairs body points with wing points.
- 13: the belly's side line (`edge_x()` in `src/belly.py`) ran on outwards up the lower facet. From y -0.6 forward it now curves in to the nose's chin
  crease: up to 0.30 m further in, skin up to 96 mm higher between the old and the new line. Bays, wells and nose outline unchanged.
- 14, only partly fixed: the valley beside the canopy is filled aft of y 2.95 (30 mm). From there to the intake lip the crease remains: the intake's upper
  skin only rests on the body's side there. Rounding it needs the two welded; blending only the normals looked patchy.
- CLIP hits 0, fin swing clear to 40, folded gear 0 points outside. Compare `out/underside_v99.png`; v98 in `out/v98/`. Owner has not judged it yet.

## v100: the rest of 14 (owner's screenshot, 2026-12-30)
- `src/fillet.py` lays a thin strip (at most 28 mm) over the valley from y 2.0 to the notch at the intake lip, tucked under the skin at its edges. Left side
  to x 1.16; the right stops at x 1.00, y 3.2, short of the gun's fairing. A soft rounded end shows at the notch. v99 in `out/v99/`. Not yet in a mod build.

## v102: surfaces blended into each other (owner's four screenshots, 2026-12-30)
- Beside the canopy ("bad weld"): `src/fillet.py` is gone. The intake's skin now runs up the body's side in a round fillet, tighter at the lip and
  wider aft (`radius()`, `scoop()` in `src/skin.py`), and is welded to the body along its edge (`join_scoop()`), both sides. The lip runs on back up the
  body and tapers out, so the old notch is gone. The gun fairing sits on top, unchanged.
- Pucker at the intake's lower corner: the same fillet and weld below. The belly's side line now fades in from y 2.2 aft instead of starting there.
- Dent and bands at the wing root: the wing's nose broke through the shoulder beside the edge, sank and came up again (`shoulder()`), and the shoulder's
  tilt, end and rounding each changed at their own y. `_blend_root()` smooths the two together from y 1.2 to -3.2; at most 7 mm.
- Shading: `soften_joins()` in `src/belly.py` evens the light over the welds; the belly doors no longer show small steps.
- CLIP hits 0, fin swing clear to 40, folded gear 0 points outside. Compare `out/v102/blend_v102_1.png` to `_4.png` (left v101, right v102); v101 in
  `out/v101/`. Not yet in a mod build. Owner has not judged it yet.

## v103: hard bend and boxy fin support (owner's two screenshots, 2026-12-30)
- Bend: the lower corner line behind the main gear dipped to y -6 and turned up at once. `LOW_Z()` in `src/skin.py` climbs in one even curve from y -4.4
  to -7.4; up to 54 mm higher at y -6.
- Fin support: the separate `finbase` slabs are gone. The body's own skin swells to within 6 mm below the fin's root (`swell()` in `src/skin.py`), as wide as
  the fin is thick there, and runs out into the skin on both sides, ahead and at the tail. Nothing rises above the root's plane, so the fin turns freely.
  The shelf's inner slope down to the deck is gentler (.45, was 1): the steep one folded under the swelling. `finbase1` / `finbase-1` no longer exist as objects.
- CLIP hits 0, fin swing clear to 40, folded gear 0 points outside. Compare `out/v103/blend_v103_bend.png` and `_fin.png`; v102 in `out/v102/`. Not yet
  in a mod build. Left over: small jagged shading at the last 0.6 m of the tail tip (y -8.1 to -8.7), and a faint smudge on the lower edge near y -6.6. Owner has not judged it yet.

## v104: the nose gear goes under the pilot (owner, 2026-12-30), mod 0.27.0, not yet seen in game
- The stowed wheel turns flat; hinge y 3.47, z -.84 (was 3.40, -.62); bay ceiling -.69 and half width .36 (were -.16, .21); doors open 109 degrees, rear end y 3.33.
- The drag brace slides (two tubes a side from a mount ahead at y 3.90), it no longer folds at a knee.
- Stowed gear under the seat tops out at game y -.49; the cockpit floor is -.44. CLIP hits 0. v103 in `out/v103/`.

## v105 to v108: surface artifacts (owner's screenshots 29 to 34, 2026-12-30). The game still runs v104 (mod 0.28.0)
- 29, dotted line on the wing root, and a black line on the spine: real cracks. `cut()` split the upper skin too when it cut openings below, and
  `drop_spikes()` opened the spine. `cut()` now leaves the upper skin alone unless `top=True`; v105's stitching is gone.
- 30, lumps ahead of the panels: `old_top()` in `src/skin.py` eases the engine humps in along y (v107).
- 31, spikes ahead of the aft bays: the skin's own lines crossed the belly's line at a sliver. `sculpt()` in `src/belly.py` draws those points onto the
  line; `src/vents.py` puts back the hard edge its cleaning removed. 32: that cleaning stopped 25 mm short of the skin's end.
- 33: a crease on the rib at the trailing edge, wing and body up to 4 mm apart; both now use the same rule. The upper marked line is Blender's floor grid.
- 34: the belly's side line bulged at y -.6, below the side bay. It now bends evenly from y -2.9 (`LINE_Y0` in `src/belly.py`). Gear, bays, doors unchanged.
- Also: steps on the outer vent doors, a faint streak behind the intake's lower corner (shading only).
- CLIP hits 0, fin swing clear to 40, folded gear 0 points outside. Compare `out/v108/artifacts.png`; v107 in `out/v107/`. Owner has not judged it yet.

## v109, mod 0.29.0 and plugin 0.4.0: the hover doors open in game (deployed, not yet seen)
- `src/poc_mesh.py` leaves the lift fan and hover vent moving parts out of the still mesh and writes `plugin/vagabond_vtol.bin`/`.frames`.
- The plugin (`tools/gear`) opens them over 1.5 s once `nozzle_FL` has swivelled 3 degrees from its rest, and shuts them after.
- Not done: roll slats do not follow the stick in game; the lift fan's rotor is not in the exported model.

## Decided by the owner
- Belly is **B3T** (mock: `tools/belly_smooth_mockup.py`, kind `B3T`). Replaces the locked v83 belly.
- Gear stands about 10 cm taller.
- Fix the whole nozzle area: spike, petals, sliver and block where they meet the belly.
- Main gear doors: **F-22 variant B** (`tools/gear_f22_cutout_mockup.py`), with cut edges lined up with the wing (front edges to the leading-edge angle, rear to the trailing edge, long sides along the airflow) and shut doors flush, hairline gap, no lip. Built (v85).
- Vents stay; the single swivel nozzle is a parked backup.

## Open
- Bay hinge edge curve: recommended to leave as is; owner has not confirmed.

## Built (Walt)
Stages: 1 belly skin, 2 nozzle area, 3 hinge lines and clearances, 4 taller gear and doors, 5 intake lip, checks, renders in `out/b3t/`.
Progress is logged below. If a stage is not listed, treat it as unfinished, even if files are already edited.

## Resuming elsewhere
- Work up to B3T v84 is committed and pushed; `git pull` to resume.
- `out/` is git-ignored, so renders and mockups do not travel with the repo; they can be rebuilt.
- The desktop game was last left in dev mode (`./mode.sh play` switches back).

## Progress
- **Stages 1 to 5 built together, v84, build clean (0 CLIP hits), 2026-12-28 12:25.** Checkpoint: `out/ckpt/stage5` only; there are no copies of stages 1 to 4.
  - 1 belly: new `src/belly.py`, replaces the old sculpt in `src/build.py`.
  - 2 nozzles: hinge blocks share the skin's points, knuckles close the slit. Nozzles and thrust line not moved.
  - 3 clearances: missiles 7.2 cm, vent duct 21 cm. Bay doors turn on straight pins, but the skin edge at the hinges still curves (front 30 mm, rear 16 mm).
  - 4 gear: `GROUND` -2.07; struts draw in 9 cm (main) and 10 cm (nose) to fold. Open bay doors clear the ground by 7.1 cm (v83: 18).
  - 5 lip join smoothed, renders in `out/b3t/`.
- **Next:** owner looks at `out/b3t/` and `out/doorsB/`; owner decides on the hinge edges; Unity gear height (`MoveGear`) not refitted to the taller legs. No half-finished edits.
- **Main gear doors, F-22 variant B (chunks 1 and 2: outline, wells, clearances), clean build, 0 hits.** `src/main_wells.py`: `FRONT`, `REAR`, `outline()`.
  - Seen from below, front edges run at the wing's leading-edge angle (38 deg), rear edges at the trailing edge's (19 deg), wing-door hinge along the airflow. One point per end on the wing door, so each door stays convex and the plane cuts still work.
  - The mock's points were shallower (8 cm); at the true wing angle the front point reaches 38 cm ahead of the seam, the rear one 17 cm.
  - The wells' end walls follow the outline (`wall_at`). The mock's side/wing door overlap is gone.
- **Chunk 3, flush fit and sight lines, v85, clean build (0 CLIP, 0 GEAR hits).** Renders in `out/doorsB/`.
  - Shut doors: 1.5 mm trim each side (was 3; `MAIN_GAP`), door rim level with the skin to within 0.4 mm. The belly-hinge corners lost their wide wedge.
  - Seen into the shut wells from below: 7.5 / 7.2 cm2 right / left (was 20.8 / 20.0). What is left is mostly the 16 cm gap in the strip behind the seam, where the leg's post passes 2 mm from the wing door.

## Where the owner left off (2026-12-28)
- Door B (v85) is built and pushed. **Waiting on the owner:** happy with the simpler wing-angle shape, or bring back more of B's corners? Renders: `out/doorsB/` (desktop only).
- Also unconfirmed: leave the curved bay door hinge edges as they are (recommended).
- Not started: Unity gear height (`MoveGear`) and an in-game build of v85.
- Nothing is running; do not start further work until the owner is back.

## v86: main gear doors are mockup B (2026-12-29)
- Owner approved the wire ("LGTM, please build"): B's outline from `tools/gear_f22_cutout_mockup.py`, middle line on the wing and body join. Replaces the
  v85 wing-angle outline, and B's end angles stand as drawn. Corners are `FRONT` and `REAR` in `src/main_wells.py`.
- To clear B's flared side door ends: the well's end walls stand back beside the side door (`wall_at`), and the rear seam corner is 2 mm shorter.
- Full build: CLIP hits 0, folded gear 0 points outside. Renders `out/mockup/gear_join/v86_*.png`; v85 model saved in `out/v85/`.
- Open: the lowered side door's long edge is slightly wavy; door inner faces and main wells have no ribs. Not in game.
- `stock/fighter1.pkl` and `stock/brawler.pkl` are not in git, so a build on a fresh clone needs the game installed.

## v87: straight join under the main doors (2026-12-29)
- The side door's edge sagged because the join bends at y -3.4. `straighten_join(-.50, .50)` moves the skin, up to about 13 mm, before the cut.
- Outer face untrimmed (1.5 mm gap all round); the back edge alone draws in 4 mm at the four corners (`RELIEF`). Full build: CLIP hits 0. Seen into
  the shut wells from below 6.0 / 7.5 cm2 right / left (v86: 6.5 / 6.0). v86 model in `out/v86/`.
- `POST_GAP` .080 to .065 (at .060 the leg hits the wing door). Seen past the shut doors, cm2 right / left (v86 in brackets): below 5.2 / 6.8 (6.5 / 6.0),
  45 deg 13.8 / 14.0 (16.5 / 18.5), 20 deg 2.2 / 6.5 (5.2 / 3.0), front 3.2 / 3.2 (4.8 / 3.8), rear 3.8 / 3.8 (4.2 / 4.8).

## v88: wing root slope, option B (built 2026-12-29)
- Owner picked B over A (pictures: `out/mockup/bulge/slope*.png`). In `half_thick()` in `src/skin.py`, the bulge over the folded main wheel now runs as
  one even slope from behind the wheel well to the trailing edge.
- Full build: CLIP hits 0, folded gear 0 points outside, main door sight lines same as v87. v87 model in `out/v87/`. Not in game.

## v89: shoulder pimple smoothed (2026-12-29)
- Owner saw a dark bump on the right shoulder ahead of the vent doors (in v87 too, both sides). `old_top()` in `src/skin.py` now averages a small
  patch round x .82, y -4.65. Full build: CLIP hits 0. v88 model in `out/v88/`.

## v90: crease at the leading edge corner (2026-12-29)
- Owner saw a diagonal dent running into the corner where the leading edge turns (pre-existing). `shelf_line()` in `src/skin.py` now changes the shelf's
  tilt over a longer stretch round y -.25, fading out at the edge. Full build: CLIP hits 0. v89 model in `out/v89/`.
- A small soft patch remains right at the corner; owner has not judged it yet.

## v91: ridge on the outer wing root (2026-12-29)
- Owner saw a ridge by the hinge line near x 3 (pre-existing). The straight shoulder line landed on the wing with no rounding; `shoulder()` in
  `src/skin.py` now keeps the radius there. Full build: CLIP hits 0. v90 model in `out/v90/`. Owner has not judged it yet.

## Fin front floats (found 2026-12-29, fixed by v92)
- Since v88 (slope B) the front bottom corner of each tail fin stands about 13 cm above the body (v87: under 1 cm at the very front). The build checks do not catch it.

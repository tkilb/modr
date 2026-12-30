# Handoff: B3T belly (2026-12-28)

## FIRST TODO next session (owner, 2026-12-30)
- V fin movement: start with **animated wire mocks**, with realistic movement ranges, not exaggerated ones. Show them before building anything.
- Suggested, not yet agreed: fixed front of the fin running into the body, with a moving flap on its back edge (drops the all-moving fin). The owner
  disliked the solid mocks of the wedge, fill and plinth ("look pretty bad").
- Ranges: the Ifrit's figures are in `docs/animation_and_flight_controls.md` (with the clearance study); agree ours with the owner.
- Model is v91, uncommitted. The fin front still floats about 13 cm (see the end of this file). v87 to v90 are in `out/` (desktop only).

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

## Open: fin front floats (found 2026-12-29, not fixed)
- Since v88 (slope B) the front bottom corner of each tail fin stands about 13 cm above the body (v87: under 1 cm at the very front). The build checks do not catch it.

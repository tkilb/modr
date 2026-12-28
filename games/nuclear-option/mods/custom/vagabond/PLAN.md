# Plan: finish the outer shell (2026-12-25)

## Side-fold reshape, in parts (owner approved 2026-12-28: "I like it!!"; resume from the first unticked box)
All three parts done (2026-12-28). The nose spring change is uncompiled.
Design: `tools/gear_side_mockup.py`, images `out/mockup/gear/side_*`. It replaces the main gear below (nose unchanged).
Rules: body-hinged, folds outward, today's belly, max 2 flaps per gear, no fixed plate or slots, mains beefier than nose.
- [x] 1. Doorways, side door and wing door, wells (incl. wing joint inner end caps)
- [x] 2. Braced arm, post, ram, links, wheel; slimmer post collar (tyre gap 6 mm at hard squeeze, want 10+) and longer
      strut overlap (13 cm now)
- [x] 3. Full build, clip, hole and fold checks on both sides, renders

Notes:
- Part 1 done (2026-12-28): full `./build.sh` gives CLIP hits 0 over the whole motion, both sides, also with the bay doors opening past the
  lowered gear; folded gear 0 points outside. These checks used stand-in legs; part 2 ran them again with the real ones.
- `src/main_wells.py`: creases found on the uncut skin, outlines `SIDE_PLAN` / `WING_PLAN`, wells, wing joint end caps, timeline `MAIN_SEQ`
  ("doors shut" is the nose gear's, unchanged). Doors: `well_door_side1/-1` (155 degrees) and `well_door1/-1` (wing door, 100 degrees).
  `well_door_small*` and `well_door_leg*` are gone.
- Part 3 done (2026-12-28): the side door's seal reaches 28 mm (wing door 12: the wheel brushed anything from 20), corner strip end margin .031.
  Full `./build.sh`: CLIP hits 0, both sides folded 0 points outside. Seen past the shut doors, worst side: 20 cm2 below, 18.5 rear, 14 from
  45 degrees outboard, 12 front, 9 from 20 degrees (this replaces the figures below). Final views: `out/mockup/gear/final_*.png`.
- Side door ends angled (owner, 2026-12-28: "angled ends, no saw teeth"; accepted "for now", so it may change until UV unwrapping): `SIDE_SLANT` .18 m longer at each end along the hinge than at
  the seam; the wing door is unchanged. The well flares with it, and `relieve_corners` shortens the hinge-side corners 6 mm. .28 hit the body.
  Full build: CLIP hits 0, folded 0 points outside. Seen past the shut doors now about 44 cm2 from 45 degrees outboard, 24 rear, 18 below,
  12 front. Renders `out/mockup/gear/p10_*.png`.
- `corner_strip` covers the seam between the two doors. Since 2026-12-28 (owner: the lip on the hanging side door looked odd) it rides on the wing door's
  back, inside the well. So the wing door now shuts before the side door (`MAIN_SEQ`), and the lip has an 18 cm gap where the door swings past the post.
  Cost: seen past the shut doors rose to about 35 cm2 from 45 degrees outboard (was 27), 19 from the rear (14), 11 from the front (6), 7 from below (2). `fit_door` has a new
  option `under`: these doors' seals reach 6 mm out behind the frame. `fan_duct_bay_welledge*` is the wells' dark lip.
- Part 2 done (2026-12-28): full `./build.sh` gives CLIP hits 0 and both sides folded 0 points outside. `src/main_legs.py` has the real shapes on
  the mockup's layout and motion: two forged I-beam limbs, middle beam with the ram's fork, stepped post, forked torque links, foot, axle, brake,
  ram with a fixed mount (new part `main_ram_mount`). `src/nose_leg.py` uses its helpers (`solid_tube`, `bar`, `aim`, `X_`, `Y_`, `Z_`, `RUBBER`): keep them.
  - Tyre to post: 11.4 mm at the tightest of 0, 5, 10, 15 and 20 cm of squeeze (build line `GEAR main strut overlap`). Post 84 mm radius low
    down, collar 88 (was 90 and 102). Strut overlap 19 cm hanging, 31 standing.
  - The post's top is a cone: the wing door's edge passes it at 7 % of the motion with about 9 mm to spare. A taller or squarer top hits it.
    `src/main_wells_check.py` now samples the nearest distances there too.
  - The main tyre's sidewall is now rubber (it was coloured as rim). The nose tyre has the same fault, left alone (`NWR*.73` in `src/nose_leg.py`).
  - Close-ups, both sides: `out/mockup/gear/p8_*.png`. Stores hidden, extra fill light.
- Open, for part 3: thin sight lines past the shut doors (build line `GEAR main wells seen past the shut doors`, 5 mm rays, light well or gear
  seen): per side about 27 cm2 from 45 degrees outboard, 14 from the rear, 6 from the front, 2 from below and from 20 degrees. Likely the 3 mm gap at the side
  door's lower edge, where the view passes over the 12 mm seal (not traced). Try `wide=.020`; the corner strip's .015 end margin must then grow too.
- Tightest: side door to body 3 mm (its own frame gap), door to door 5 mm shut, tyre to body 20 mm at 75 %.
- The previous outward gear (its blend and `main_*.py`) is saved in `out/old_gear/` (not in git). The mockup script only runs on that blend.
- Not done: the final renders have not been viewed, only close-ups of the right side.

## Gear build, in parts (owner approved 2026-12-27; resume from the first unticked box)
Approved: retraction motion in `tools/gear_retract_mockup.py` (incl. the 3 cm panel corner move and the higher main ram
mount) and nose "trimmed B" in `tools/nose_gear_tough_mockup.py` (doors 115 degrees). Model only; Unity comes later.
One part at a time. Save to disk as you go and keep the notes below current, so a fresh agent can carry on.
- [x] 1. Main wheel wells and doors in `src/`
- [x] 2. Main legs, fixed leg panel, rams and wheels
- [x] 3. Nose leg (trimmed B) and nose doors
- [x] 4. Full build, clip and fold checks, gear up/down renders

Notes:
- Part 1 done (2026-12-27): full `./build.sh` gives CLIP hits 0. `src/main_wells.py` cuts the wells and doors and holds the timeline
  (`MAIN_SEQ`, `main_step(q, name)`); `src/main_wells_check.py` holds the clip checks. `pose(gear=q)` drives the doors.
- The leg panel is `well_door_leg1/-1` (list `main_panels`), cut shut.
- Part 2 done (2026-12-27): full `./build.sh` gives CLIP hits 0 and nothing outside the skin when folded. `src/main_legs.py` builds the legs, rams,
  panel brackets and the real Revoker wheels (`stock/fighter1.pkl`, 87 %); `pose(gear=q)` moves them and the panel. The stock main legs are gone.
  `src/main_wells_check.py` and the `GEAR` loops in `build.py` check the real parts. The two panel brackets sit .18 and .30 m down the strut, not .09
  and .27 as in the wires (the upper foot poked through the panel). The panel's inner front corner is cut back 12 mm (its thickness caught the skin).
- `drop_spikes` in `main_wells.py` removes faces' zero-width spikes near the wells. Possibly the dark slivers below; not looked at since.
- Part 3 done (2026-12-27): full `./build.sh` gives CLIP hits 0 over the whole motion and nothing outside the skin when folded. `src/nose_leg.py` builds the nose leg (parts `nose_*`), `nose_leg_pose(q, ext, steer)` moves it on the main legs'
  timeline, `src/nose_check.py` checks it. Doors open 115 degrees and shut over 77 to 100 %. The stock nose leg is gone; `src/gear.py` only sets up lists.
- The wheel is the real Brawler one at 85 %: `stock/brawler.pkl` (not in git), made from `out/gear_survey/CAS1.pkl` because the game was not at
  the default path. `tools/extract.py` can also make it from the game, not tested; it now skips files already in `stock/`.
- Added to the mockup's leg: the hinge and the brace's fixed shaft run out to 8 mm from the well walls, so they do not float; the brace lug is a fork.
- Open, for the owner: steering. The mud guard's top corner meets the right-hand door's seam strip once the strut is squashed: free to 60 degrees or more
  standing, 44 at 2 cm of squash, 34 at 4 cm, 26 at 8 cm. The build prints this as `GEAR nose steering`; it is not counted as a CLIP.
- The nose mockup scripts no longer run on a newly built `out/vagabond.blend` (they need the stock legs).
- With `gear=0` the legs hang 12 cm longer (in the air), so the tyres are 12 cm below `GROUND`; `main_legs_pose(0, ext=0)` stands them on it.
- Open, cosmetic: a few small dark slivers on the skin near the wells, at about (1.25, -4.18), (1.25, -2.91) and on the big door near x 2.2. Cause not
  found; not checked whether they were there before. No strip hides the two seams beside the leg panel (6 mm gaps).
- The big door is cut from the body and the wing (joint at x 2.2) and welded. Both skins' end caps are removed across the well.
- A full build takes about 3 minutes: run it in the background.
- After part 2: panel-to-body gap is only 1 mm with gear down; final gear-down and gear-up renders not yet viewed.
- Part 4 done (2026-12-27): full `./build.sh` gives CLIP hits 0, main and nose folded 0 points outside. Renders: `out/mockup/p4_*.png`
  (standing, hanging, up; below, front, side, three-quarter, close-ups). The 1 mm panel-to-body gap does not show in them.
- Part 4 defects fixed (2026-12-28): full `./build.sh` gives CLIP hits 0, both gear checks 0 hits, nothing outside the skin folded.
  - Bracket feet sit inside the sloping panel (`src/main_legs.py`). `src/main_wells_check.py` now checks bracket against its panel's
    outer face (old geometry: 47 points proud per side; now 0).
  - Well floor sliver: the end walls of `fan_duct_bay_well` are sampled finely (`src/main_wells.py`). Gone in the close-up; two floor
    spots, near (1.18, -4.16) and (1.23, -2.89), are still within 1 mm of the skin and were not seen.
  - Nose door strip: a web joins it to `well_door_nose1` (`fit_door` in `src/build.py`). The other nose door has no strip.
- Open: a thin slit through the big main door `well_door1` at about (2.198, -3.41 to -3.34), a small dark tick in `p4_close_up_main.png`.
  Cause: in the body/wing weld (`main_wells.py`) the body half has a point on the x 2.2 joint, (2.2, -3.348), that the wing half's edge
  lacks, so `rim` treats it as an edge and pulls it in 3 mm. Likely fix: split the wing half's edge there before `remove_doubles`.
  Not tried; the left door was not checked.
- `out/mockup/p4_*.png`: only the main close-ups, `close_nose_front`, `close_up_main` and `close_up_main_low` were redrawn since the fixes.

- Waiting on the owner (2026-12-28): at most 2 flaps per gear. Wires and solid views in `out/mockup/wires_2flap_*.png`
  (`tools/gear_2flap_mockup.py`, run on `out/vagabond.blend`): A = small door fixed shut with strut slots; B = A plus the
  leg panel's bent top (x 1.11 to 1.205) fixed too. `src/` is unchanged for this; the `well_door1` slit is not fixed yet.
- 2026-12-28: the owner cancelled option A (and B): the gear is to be reshaped instead. The slot work was taken out of `src/` again.
  The `well_door1` slit above is fixed (`main_wells.py` splits the edge on the x 2.2 joint before welding, both sides).

## Landing gear: test in game first, then model (2026-12-26)
- [ ] Test in game with the Vagrant's gear assets: F-22 style mains (wheels y -3.5, x 2.19, pivot x 1.0, fold out and
      forward), nose gear back to y 3.5 folding forward, weight at y -2.3 (0.12.0:
      everything seen moved 1.71 m forward over the Vagrant's physics; vertical struts, no side-swing yet). Wires: `tools/gear_f22_mockup.py`.
- [ ] Only if it works: model the struts, wells and doors to match.

## Todo: a more interesting belly (owner, 2026-12-26)
**Built in v82 (model only, awaiting the owner's verdict):** option A2, creased twin bulges. The valley is 8.6 cm deep at both
bays and 5 cm at the lift fan. The door pairs no longer brush at the centre seam. Render: `out/mockup/belly/v82_belly.png` (not in git).
**v83 (model only, awaiting the owner's verdict):** blend option B2: ridges forking into the vent doors, trunks sloping to one straight
line a side, trough carried aft and rounded. Valley 11.4 cm at the front bay, 10.5 at the rear, 7.2 at the lift fan. Image: `out/mockup/belly/v83_belly.png`.
Check the model as it stands with `NOW=1 NODRAW=1` and `tools/belly_blend_mockup.py`.
The bottom is flat and less convincing than it could be. Look at the F-22 and F-35 and mock up in wire first.
Ideas to try, none agreed:
- [x] (v82) F-35: a raised bulge along each weapon bay, with a shallow trough on the centreline between them.
- [ ] F-35: faceted sensor blister under the nose.
- [ ] F-22: a clear chine and step where the intake trunks meet a flat bay floor, so the two read as separate shapes.
- [ ] Both: sawtooth edges on every door and access panel, lined up with the wing sweep.
- [ ] Small detail: panel lines, vents, antenna blades, drain slots.

## Todo: justify the VTOL power (owner, 2026-12-26)
Final tuning is a subplan, after the weapons are in and tested: [PLAN_POWER.md](PLAN_POWER.md).
The jet is very powerful and the owner loves flying it. It may need tuning down, but it must stay better to fly than
the Vortex ("the brick"). Find a reason and a price for the power. Ideas, none agreed:
- [ ] The story: an F-35B-style shaft-driven lift fan (already on the model) that adds hover thrust.
- [ ] Price it: higher cost and rank in game, so it does not replace the Ifrit for free.
- [ ] Thirsty hover: high fuel burn while the nozzles are down.
- [ ] Less fuel or payload than the Ifrit, as the room the fan takes.
- [ ] If still too strong: trim thrust in small steps, checking hover after each (now 200 kN plus 20 kN of burners).

### Sell the power visually (owner, 2026-12-26)
"The cute extra two fans in the back won't convince most." The hover thrust has to look as big as it flies.
Ideas, none agreed; mock up in wire first:
Rear vents and nozzles are briefed separately for another agent: [PLAN_REAR_VTOL.md](PLAN_REAR_VTOL.md).
**Built in v80, vent doors redone in v81 (model only, awaiting the owner's verdict), `src/vents.py`:** a big vent under each engine (about 1.0 m2 a side),
a ramp in each duct that blocks the nozzle and feeds the vent, paddles that close until their tips meet, and roll vents under
the wings (`pose(..., roll=1)`: 1 is full right stick). In game all of it is still exported shut and nothing moves.
- [ ] **Vent doors** (`src/vents.py`), four doors kept. Shape done in v83 with the belly blend; the tiles are still parked.
  - (done, v83) Line up the pointed ends of the vents with the wing's edge angles (they were drawn by eye), for stealth and a better match.
  - (done, v83: 10 to 21 degrees) Soften the creases between doors, except the one on the belly's lower corner (x .70), so they do not look faceted.
  - Brighten the bronze and blued tiles: from a distance they nearly vanish in the shade under the belly.
  - (done, v83: no clipping, 11.9 degrees nose up; v81: 12.3) Recheck clipping and the ground touch angle.
- [ ] Rear nozzles that visibly swivel down as one big duct each (F-35B three-bearing style).
- [ ] A larger front lift fan with tall open doors, its blades clearly visible from the side.
- [ ] Wing-root roll posts, so there are four visible points of lift.
- [ ] Effects in hover: exhaust glow, heat haze, flames under the nozzles, heavy dust and spray.
- [ ] Sound: a deeper, louder roar as the nozzles come down.

## Todo: new HUD icon for the new engines (owner, 2026-12-27)
The new engines will not be nozzles, so the nozzle gauge gets its own icon and name once the rear design is picked.
The current gauge is fine until then (smaller than before, cause not found).

## Order of work (agreed 2026-12-25)
1. **Rear shape:** nozzles and hood, fin roots, tail end. Do not blend into parts that are about to change.
2. **Blending:** rebuild body, intakes and wing roots as one skin, nose to tail.
3. **Cuts and fit:** refit doors, bays and wheel wells, and seat the canopy.
4. **Detail:** panel lines and control surfaces, then gear, weapon points, hit boxes, textures and cockpit.

Steps 1 and 2 are one design problem (the rear needs work too). Using Opus for them was suggested.
Blending is not left to the end: everything cut from or fitted to the skin would have to be redone.

## Todo: stealth weak spots (review of 2026-12-26)
Judged from the shapes, not a radar calculation. Cheapest win left: the gun port door.
- [ ] External missiles: by far the biggest return. A non-stealth loadout; fly clean otherwise.
- [x] Engine fan visible down the intake: closed by the owner (2026-12-27) without curving the duct. Each throat ends in
      a dark cap and the intake has no fan face (checked in `src/skin.py`, not in game).
- [ ] Nozzle area: thin side plates, gaps and the centre blade. Could fair the plates in and sawtooth the trailing
      edges (the look was chosen for the vectoring).
- [ ] Open gun port: add a flush door.
- Side vent louvres: only open in hover, fine as is.

## 1. Rear shape

### Tail slope (built 2026-12-25, awaiting the owner's verdict)
Owner chose the short belly slope. Engines sit 25 cm lower (`TAIL_DROP`), the top slopes down to them behind the rear
weapon bay, and the belly sweeps up from `RISE_Y0`, so the flat face under the nozzles is gone. To make room, the rear
missiles moved 42 cm forward and the front ones 15 cm, with the bay doors. **The Scythes stay** (owner); lengthening
the aircraft is the last resort if space runs out again. Clip check 0 hits and no missile overlaps with the doors shut;
missiles dropping past the door edges is not checked.

### Flat rear bay and hinge blocks (v43, built 2026-12-26, awaiting the owner's verdict)
- Rear bay doors shortened at the back (ya -6.08) so they stay flat; two Scythes still fit over the opening.
- The belly rises in one straight line from just behind them (`RAMP_Y`) to the lower hinge block, about 16 deg.
- A hinge block behind each KR-67 paddle and a side plate each side (`lip_hinge_*`). Clip check 0 hits.
- Tail length, engines and fins unchanged. Rear bay is now shorter than the front.
- v44: side vents widened to x .68 to .99, about matching each rear exit area.
- v45: walls close the belly panel's sides and aft end (no daylight under the tail); side vent doors open 60 deg, not 95.
- v46 to v52 (owner's clipping reports): vent vanes follow the skin, 6 mm vent seam; exhaust fairings start on the
  deck and belly panel edges, flush; body corner tucked inside the tail fairings; wing cut out of the cannon port;
  the belly rolls into the rise over 0.55 m (`CURVE`), no crease.

### Ifrit-style tail and side vents (v40, built 2026-12-26, awaiting the owner's verdict)
Owner chose these from wire mockups; they replace the lobster nozzles and the v39 tail below.

- KR-67 vectoring paddles (game mesh), tips level with the fin ends; a slim centre spine ends on the same line.
- v41: engines back to their earlier height (`EXIT_DROP` 0, owner); the belly ramp is about 24 deg. Ducts `DUCT_ADD` .83 m.
- Lower belly corners chamfered from x .70 (`CHAM_X`); weapon bays unchanged.
- Side vents aft of the rear bay for a tripod hover: two doors a side, pointed at both ends, vanes behind. No roll posts.
- Paddles close in the hover; the side doors follow the VTOL fraction. Clip check 0 hits.
- Not done: the diverter flap inside the duct, anything in game.

### Longer ducts (v39, built 2026-12-25, awaiting the owner's verdict)
Owner asked for a rear bay as big as the front one, with the V fins kept where they are and the gap between fin end and
engine end closed. The ducts are 1.31 m longer (`DUCT_ADD`), so the nozzles finish level with the fin ends. The belly
holds -1.17 (`KEEL`) through the rear bay, and the rear bay doors are 9 cm longer. Clip check 0 hits. This replaces the
tail positions described above (`RISE_Y0`, rear bay depth). Not checked in game: hover balance and tail strike.

### Lobster nozzle (v38, built 2026-12-25; replaces the hoods, flaps and vertical vanes)
Owner chose this over wire mocks: smaller openings, nothing stowed in the exhaust, no F-22 style flaps.

- Exits 0.56 x 0.30 m (were 0.70 x 0.34).
- Top and bottom each have a fixed lip just aft of the exit, with plates nested outside it, small at the root to large
  at the tip: three moving on top, two below. Lips reach about 0.2 m aft and 9 cm above and below the exit.
- Top plates curl down for pitch down (30 deg at the tip) and VTOL (72 deg), bottom plates curl up for pitch up.
- One horizontal double-wedge vane across each exit tilts 15 deg with them. No vertical vanes for now (owner).
- No yaw from the nozzles.
- Clip check 0 hits; the fixed top lips join the rear deck and are excluded.
- Tail underside cleaned up: one sloped panel (`belly_aft`) from behind the rear bay to the bottom lips closes the old
  dark slot and replaces the creased skin; engine casings stay inside it, the centre wall sits flush, and the fin
  fairings have straight edges instead of waves. The owner has not yet judged it.
- The deck and fairings have not been reshaped round the lips; the owner has not yet judged the blend.
- In game: five plate rotations and one vane per engine; not started.
- Fin roots, nozzle surrounds and the belly panel were rebuilt as one skin in v71, see section 2.
- The lift fan exhaust points straight down whenever it is open, and angles 20° forward (110°) only to go backwards.
  Its louvre vanes are built (v35: `vanes`, `REVERSE` in `src/build.py`); the owner has not yet judged them.
- Earlier versions are only in `out/mockup/` on the desktop (`out/` is not in git), as are the renders and the
  nozzle animation.

For the test flight later:
- Unknown: whether the Vagrant's `DuctedThrustSystem` per-swivel `swivelDegrees` is a hard stop or a scale (rear at 95°, fan at 110°).
- Holding the fan at straight down while the nozzles are partway probably needs a small BepInEx plugin.
- This would replace the Vortex VTOL movement named in `STATE.md`.
- Reverse from the fan alone is estimated at about 40% of the Vagrant's braking.

### Nose (v53, 2026-12-26)
Owner approved the wires (`out/mockup/nose-cockpit/nose.png`): F-35 profile without the chin sensor, same length, canopy, gear and
bays unchanged (`RADOME` in `src/build.py`). v54: tip 14 cm lower and finer, straight top, level chin, from the owner's side photos. v55: nose sections built straight from the table (no ripple), corner chamfer fades in from y 4.0, no shading ridge at y -3. Next, a separate pass with the blending: diverterless F-35 style intake
(bump, raked mouth on the wing and fin angles, fan hidden). Side bays may move to suit it.

### F-35 style intakes and canopy (v56, 2026-12-26, owner approved the wires)
- `INTAKE` in `src/front.py`: raked mouth, canted side, bump ahead of it (`bulge` in `src/build.py`), side bays moved.
- Canopy 10 cm prouder with a shorter, steeper windscreen: **undone in v75**, the canopy is the game's own part and cannot be reshaped.
- v58: the intake tail's pinch for the main wheels is gone (`TUCK_*` removed); a long taper clears the folded wheels
  and the wheel doors are untrimmed.
- v59: wing root blend built (`ROOT_EDGE`, `cheek_ring` in `src/build.py`); side face flat up to the side bays' tops,
  so the bays stayed. Clip and gear checks pass. Awaiting the owner's verdict.
- Curved duct: not needed (closed 2026-12-27, see the stealth list).

### Belly tail dimple (v60, 2026-12-26)
Centre valley 13 cm deep and 0.9 m wide on `belly_aft`, from behind the rear bay to the nozzles (`DIMPLE_*`).
- v61: tail panel welded into `body` as one skin; the valley starts at y -6.45, clear of the rear bay doors.
- v62: all weapon bay doors dead flat: the skin under them is pressed onto a plane before cutting (`iron()`).
- v63: levelled the 2 cm swell that left just behind the rear bay doors.
- v64: the v63 levelling had clamped the start of the roll flat, leaving a hard break. The belly now rolls into the rise
  from the door ends over 0.70 m (`CURVE`). Clip and gear checks pass.
- v65: the V-shaped centre valley read as a dent (owner). Now a rounded, smooth-shaded trough (`DIMPLE_*`) fading in from
  the flat bottom between the engine humps. Clip and gear checks pass.
- v66: the belly tail is lofted from cross-sections from the rear bay doors aft (`SECTION` in `src/build.py`), replacing
  the clamped ramp and pushed-in valley: two rounded engine humps and a soft valley. Clip and gear checks pass.
  Owner: "looks much better" (2026-12-26).

## 2. Blending (engine intake direction, owner, 2026-12-25)

The whole airframe blends like the F-35, **wings included**: smooth, and still stealthy.

**Built in v71 (stages 2, 3 and 4 of the owner's list), owner: "that is one sexy looking jet" (2026-12-26).** Fine tuning continues.
- `src/skin.py`: the fuselage from y 2.95 to the nozzles is one welded skin lofted from cross-sections (spine, shoulder, wing
  root, side face, belly). No old surfaces are left inside it.
- Each wing is its own closed part from a flat rib at x 2.2 (`X_JOINT`) outwards, sharing the rib's points; the game's jets
  split theirs at about the same place. The main wheel wells are in the fuselage. The build prints buried faces and overlap.
- Side face: one shallow taper from intake to nozzles, never over 5 degrees (`FACE_X`), its top edge running down to the wheel
  well in one line (`by_wheel`). This moved each side missile 20 cm inboard and 3 cm down, and the side doors' tops 6 cm down.
- The belly goes from flat to the nose's round shape over 1.75 m (`belly_z`); over 0.4 m it showed as a bump.
- Tail: the fin supports are now body shelves that grow out of the wing's trailing edge (`trail_y`) and end in a point; the
  centre wall is a body wedge between the nozzles. Each paddle sits between two of these (`prong`), and the skin ends on the
  paddles' own curve (`paddle_z`). `boom`, `wall_mid`, `body_deck` and `belly_aft` are gone from the finished model.
- v72 (owner: the side under the fins could be more stealthy): from behind the wheel well the side face's top edge runs out to the
  fin shelf's edge on one shallow line, so the ledge and its inside corner are gone; the face leans 35 to 40 degrees, its lower
  corner rises aft in a straight line, and the shelves end in straight cuts (`section`, `LOW_Z`, `prong`). A short piece of
  ledge stays behind the main wheel: closing it there hits the wheel door.
- v73 (owner: smudges on that side): the top edge is now one curve from the wheel well to the shelf (`run_out`), where v72 had two
  sudden changes of direction, and the straight cuts at the end start on a crisp edge. The ledge closes about 0.4 m further aft.
- v74 (owner: artifact at the intake's lower inner corner): the lip's underside is as steep at the mouth as further aft (`mouth_slope`),
  so it is one flat face onto the body's lower corner (`facet_foot`) instead of a dent; the nose is shaded smooth like the rest.
- v75 (owner: gap behind the canopy; the canopy is a fixed Vortex part): the exact part is back, where `unity/Editor/VagabondMod.cs`
  places it. The spine rises up to 8 cm to meet its rear arch and fades out over 3 m (`spine_lift`), and the nose rises up to 5 cm
  over the frame's notched front edge. The lift fan door is shaded smooth.
- v76 (owner: gap wanted between canopy and lift fan door): the door's front edge is cut like the belly's fan doors and stops 12 cm
  short of the canopy frame (`FAN_FORE`); it cannot go much further aft, the fan duct starts at y 2.96.
- v77 (owner: gaps you could see through at every door; contact is fine, visible clipping is not): every door is trimmed by the same
  3 mm (`GAP`), with a dark seal behind the gap and a strip behind each centre seam (`fit_door`). Doors hinge along their own edge
  (`hinge_line`), so they no longer cut into the skin; the fan doors open 63 deg, not 70. The cyan strips along the nose are gone
  (owner).
- v79 (owner: flush, the original shape but not boxy, stealthy): the divider between the nozzles (`divider`) ends level with the fins
  again. Flat faces slope from a centre panel to a crisp edge down each side; the thin end has cut corners like the paddles'.
  Rejected: v77's round tip, and v78's Ifrit beaver tail, which stuck out 50 cm further.
- Fins stay separate, on a flat seat (`plane`). The root's front corner is clipped, but **they cannot turn yet**: about 5 to
  9 degrees one way and none the other before the root's front meets the wing root. Moving fins need a bigger clip there.
- Cannon: Revoker-style fairing drawn out of the skin on the right forward shoulder, barrel level and straight (`GUN_*`),
  muzzle at y 3.3. The old slot is gone.
- Engine casings no longer cut through the rear bay's roof or the hinge blocks.
- For destructible parts the fuselage itself still needs splitting (nose, middle, tail); not started.

The list below is what was wrong before that.

What was wrong:
- The intake reads as a box stuck on the side. It is a separate mesh (`cheek1`, `cheek-1` in `src/front.py`) pushed
  into the body, so there is a hard crease wherever the two meet.
- Its flat top, side and bottom faces meet at sharp edges along its whole length.
- At the mouth, the lower inner corner sticks out as a flat ledge.
- The wing roots and the intake's tail meet the body with the same kind of crease or edge.

What is wanted:
- The intake mouth stays a sharp raked opening; behind it the duct swells out of the fuselage and fades back into it.
- The top flows off the spine into the wing root with no ledge, the belly runs up into the lower lip, the tail fades out.
- A few edges stay deliberately sharp: nose chine, intake lips, wing edges.

How (proposed, not yet approved by the owner):
1. Loft each cross-section as one outline, from the spine over the intake shoulder into the wing root.
2. Start with the intake and wing root, show renders, then carry it aft to the tail.
3. Keep the current model intact until the owner likes the new shape.

Panel lines (owner, 2026-12-25): keep them, they are a useful guide. They stay **out of the blending**: never merged
into the skin. They are separate curves (`decal()` in `src/blender_tools.py`, listed under `# panel lines` in
`src/build.py`), laid on the finished skin after it is shaped, and they do not reach the game. `decal()` only finds the
objects in `trees`, so add any new skin object there or its lines disappear.

Tried and not suitable: filling the creases with a voxel grow-and-shrink (SDF offset in geometry nodes, 0.3 m to 0.9 m).
It shows how the masses could flow, but rounds off the stealth edges, seals the intake mouths and swallows the nose
light and canopy frame.

## 3. Cuts and fit (what the new skin must keep working)
- Side weapon bays, cut from the body.
- Main wheel wells: the side face stays inboard of them (`FACE_X` in `src/skin.py`, `|x| <= 1.2`) so the rising wheel
  clears it. The wheel doors stay shaped (owner: looks cooler).
- Lift fan doors and duct; the fan must not show through the deck.
- Clip check at 0 hits, and `GEAR main folded` with nothing out above or below the skin.
- Canopy: it is the Vortex's own (`src/front.py`, position repeated in `unity/Editor/VagabondMod.cs`). Its rear arch
  stands 4 to 6 cm above the spine, seen in game as a dark crescent. The black notches at its front, probably a gap
  between the frame's tip and the nose, also need tidying.

### Belly doors (done 2026-12-25)
- All three door seams have the same 10 cm gap with the doors shut: rear to front bay, front bay to lift fan, lift fan
  to nose gear. Keep them equal if any of those doors move.
- Nose gear doors: their hinge line sits 1.3 cm inboard of and 0.6 cm above the skin edge, like an offset hinge, so the
  open door's edge tucks into the belly. Without it there is daylight where the belly curves up to the nose. When the
  gear is animated in game, hang the doors on the same line; it stays a single rotation.

## 4. Later
- The tops of the Vagrant's main gear struts show through the wing roots in game; goes with the gear work.
- Other open shape items are listed in `STATE.md`.

## Owner's list (2026-12-26)
Stages, a build and the owner's check after each: **1** belly bays and stores (built, v68 with the broken fan door seam closed, awaiting verdict), **2** body
blending (wing root line, shoulder line, side fairings), **3** tail (fin shelves, nozzles), **4** gun; 2 to 4 built together in v71, owner likes it, fine tuning.
The owner wants Opus for stages 2 and 3. Do not start a stage until told.
- [ ] (built v71) Ragged line where the wing root blend meets the wing, both sides.
- [ ] (built v71) Shoulder line along the upper side, canopy to engine hump; smudged dent at its aft end.
- [ ] (built v71) Nozzle area rough: tidy the moving parts, keeping them separate.
- [ ] (built v71) V fins the Ifrit's way (owner): the side supports become part of the body, a tapered shelf flowing from the flank
      and ending in a point; each fin stays all-moving, tight on its flat pivot seat, no daylight under it.
- [ ] (built v71) Gun: Revoker-style fairing, right side, forward shoulder, firing level and straight (`tools/gun_mockup.py`).
- [x] Belly bays cut like the Ifrit's, side bays in place; owner: "looks good" (`tools/bay_mockup.py`). Front aft point
      28 cm, not 48, so the stores clear. Seams about 3 cm, replacing the equal 10 cm ones.
- [x] Belly stores spread wider, joint unmoved (`tools/load_mockup.py`). Rear stays at **2 Scythes** (owner).
- [ ] (built v71) Underside: the side fairing that holds the side bay juts out like a pod, with a lumpy kink at its aft end. Blend
      it smoothly into the belly and wing root, both sides, nothing sticking out (stealth). Side bays stay in place.

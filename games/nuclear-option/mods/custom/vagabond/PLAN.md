# Plan: finish the outer shell (2026-12-25)

## Order of work (agreed 2026-12-25)
1. **Rear shape:** nozzles and hood, fin roots, tail end. Do not blend into parts that are about to change.
2. **Blending:** rebuild body, intakes and wing roots as one skin, nose to tail.
3. **Cuts and fit:** refit doors, bays and wheel wells, and seat the canopy.
4. **Detail:** panel lines and control surfaces, then gear, weapon points, hit boxes, textures and cockpit.

Steps 1 and 2 are one design problem (the rear needs work too). Using Opus for them was suggested.
Blending is not left to the end: everything cut from or fitted to the skin would have to be redone.

## Todo: stealth weak spots (review of 2026-12-26)
Judged from the shapes, not a radar calculation. Cheapest wins: the intake duct and the gun port door.
- [ ] External missiles: by far the biggest return. A non-stealth loadout; fly clean otherwise.
- [ ] Engine fan visible down the intake: curve the duct.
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
- Fin roots (owner chose the flat seat): each fairing has a flat face square to its fin (`SEAT_U` in `src/build.py`),
  the fin root is cut flat 15 mm above it so it can pivot, and the deck shelf is tucked under. The fins do not move yet.
- One fairing per side (`FAIR` in `src/build.py`) carries the V fin roots aft.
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
Owner approved the wires (`out/mockup/nose.png`): F-35 profile without the chin sensor, same length, canopy, gear and
bays unchanged (`RADOME` in `src/build.py`). v54: tip 14 cm lower and finer, straight top, level chin, from the owner's side photos. v55: nose sections built straight from the table (no ripple), corner chamfer fades in from y 4.0, no shading ridge at y -3. Next, a separate pass with the blending: diverterless F-35 style intake
(bump, raked mouth on the wing and fin angles, fan hidden). Side bays may move to suit it.

### F-35 style intakes and canopy (v56, 2026-12-26, owner approved the wires)
- `INTAKE` in `src/front.py`: raked mouth, canted side, bump ahead of it (`bulge` in `src/build.py`), side bays moved.
- Canopy 10 cm prouder with a shorter, steeper windscreen. `unity/Editor/VagabondMod.cs` still places the old shape.
- v58: the intake tail's pinch for the main wheels is gone (`TUCK_*` removed); a long taper clears the folded wheels
  and the wheel doors are untrimmed.
- v59: wing root blend built (`ROOT_EDGE`, `cheek_ring` in `src/build.py`); side face flat up to the side bays' tops,
  so the bays stayed. Clip and gear checks pass. Awaiting the owner's verdict.
- Not done: curved duct hiding the fan.

### Belly tail dimple (v60, 2026-12-26)
Centre valley 13 cm deep and 0.9 m wide on `belly_aft`, from behind the rear bay to the nozzles (`DIMPLE_*`).
- v61: tail panel welded into `body` as one skin; the valley starts at y -6.45, clear of the rear bay doors.
- v62: all weapon bay doors dead flat: the skin under them is pressed onto a plane before cutting (`iron()`).
- v63: levelled the 2 cm swell that left just behind the rear bay doors.

## 2. Blending (engine intake direction, owner, 2026-12-25)

The whole airframe blends like the F-35, **wings included**: smooth, and still stealthy.

What is wrong now:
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
- Side weapon bays and cannon slot, which are cut from the intake now.
- Main wheel wells: the intake's tail is squeezed inboard of them (`TUCK_*` in `src/build.py`, `|x| <= 1.23`) so the
  rising wheel clears it, and the wheel doors are trimmed to match. The wheel doors stay shaped (owner: looks cooler).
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

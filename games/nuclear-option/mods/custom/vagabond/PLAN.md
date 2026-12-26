# Plan: finish the outer shell (2026-12-25)

## Order of work (agreed 2026-12-25)
1. **Rear shape:** nozzles and hood, fin roots, tail end. Do not blend into parts that are about to change.
2. **Blending:** rebuild body, intakes and wing roots as one skin, nose to tail.
3. **Cuts and fit:** refit doors, bays and wheel wells, and seat the canopy.
4. **Detail:** panel lines and control surfaces, then gear, weapon points, hit boxes, textures and cockpit.

Steps 1 and 2 are one design problem (the rear needs work too). Using Opus for them was suggested.
Blending is not left to the end: everything cut from or fitted to the skin would have to be redone.

## 1. Rear shape

### Tail slope (built 2026-12-25, awaiting the owner's verdict)
Owner chose the short belly slope. Engines sit 25 cm lower (`TAIL_DROP`), the top slopes down to them behind the rear
weapon bay, and the belly sweeps up from `RISE_Y0`, so the flat face under the nozzles is gone. To make room, the rear
missiles moved 42 cm forward and the front ones 15 cm, with the bay doors. **The Scythes stay** (owner); lengthening
the aircraft is the last resort if space runs out again. Clip check 0 hits and no missile overlaps with the doors shut;
missiles dropping past the door edges is not checked.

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

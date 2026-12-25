# Plan: move the intake fairing's tail out of the main wheel wells (2026-12-24)

Status: built as v33, not committed; the owner has not judged the shape yet. Done in `src/build.py` (not `front.py`),
and the taper is an S-curve starting just behind the side bays so that they do not move. The wheel doors stay shaped
(owner: looks cooler), trimmed only as far as needed with a little spare room.

## Problem
The rear end of each intake fairing (`cheek1`, `cheek-1`) covers the front inboard corner of the main wheel well.
The rising wheel passes through the fairing's underside from about 85% to 98% of retraction.

Commit e7954a6 stopped the wheel doors closing into the fairing by cutting their front inboard corner at an angle.
That did not fix the wheel. The build's clip check does not test the gear against the fairings, so it reports 0 hits.

## Approach
Taper the fairing's tail in sooner, so that it sits inboard of the well (`|x| <= 1.22`) along the well's length.
The fold path, the gear position and the intake mouth stay as they are.

## Steps
1. In `src/front.py`, pull in the lower corner and outer point of the rear intake stations (the last two in `D`, and a
   new one if the spline needs it). Start the taper well ahead of the well so there is no kink or waist.
   Station `y` values are stretched by `S()` in `src/build.py`; the well limits are in final coordinates.
2. In `src/build.py`, refit the wheel door edge (`TRIM0`, `TRIM1`, `trim_x`) to the new fairing line. It may stay angled or
   curved; a full rectangle is not a goal. The requirement is only that nothing collides.
3. If the wheel still crosses a fairing face buried inside the wing, cut that face at the skin line. Cut exactly along
   the line, or a hole opens under the folded gear.
4. Add the main gear against both fairings, through the whole retraction, to the clip check.
5. Build, and compare before and after views from below. The owner judges the new shape before it is committed.
6. Update `STATE.md`, `docs/vagabond.blend` and `docs/renders/`.

## Done when
- Nothing collides on either side: gear, wheel doors and fairings, through the whole retraction. The clip check,
  including the new gear test, reports 0 hits.
- `GEAR main folded` reports nothing out above or below the skin.
- The side weapon bays and the cannon slot are unchanged.
- The owner is happy with the fairing's shape.

## Not yet known
- Whether the taper alone clears the wheel. The estimate comes from contact positions, not from a test.
- How far forward the taper has to start to look right.

## Ruled out
| Option | Why |
|---|---|
| Trim only the door | Done in e7954a6; fixes the door, not the wheel |
| Cut the buried part of the fairing | The wheel still crosses the underside |
| Change the fold path, or widen the well | No tested path cleared the fairing, well wall and door |
| Make the fairing piece part of the door | Clears in a right-side test, but the owner finds the L-shaped door silly |

# Next: segmented hood nozzles and 20° reverse on the lift fan (2026-12-24)

Status: step 4 (lift fan vanes) built as v35, not yet judged. The hood nozzles are mocked up, not started in the model.

## Goal
- Rear nozzles tilt 0° to 95° (straight back to just past straight down) and stay there while the tilt control runs on.
- The lift fan exhaust points straight down whenever it is open, and angles 20° forward (110°) only to go backwards.
- The flat flaps are replaced by a segmented hood. The owner found flaps pushed further unconvincing.

## Mockup
`tools/nozzle_mockup.py` (two segments, on `docs/vagabond.blend`, does not save the model):
`blender -b docs/vagabond.blend --python-exit-code 1 --python tools/nozzle_mockup.py`, renders in `out/mockup/`.
The owner has not yet judged it.

## Steps
1. Owner judges the mockup; try three segments for a smoother bend.
2. Trim the corner of the first segment that shows underneath at 95°. Judge the step between segments when stowed.
3. Move the hood into `src/build.py`, with side walls thick enough to export, and clip check the whole sweep,
   including segment against segment and against the nacelle.
4. Add louvre vanes to the bottom of the lift fan duct. Done in v35 (`vanes`, `REVERSE` in `src/build.py`).
5. Untextured test flight for the angles.

## Not yet known
- Whether the Vagrant's `DuctedThrustSystem` per-swivel `swivelDegrees` is a hard stop or a scale (rear at 95°, fan at 110°).
- Holding the fan at straight down while the nozzles are partway probably needs a small BepInEx plugin.
- This would replace the Vortex VTOL movement named in `STATE.md`.
- Reverse from the fan alone is estimated at about 40% of the Vagrant's braking.

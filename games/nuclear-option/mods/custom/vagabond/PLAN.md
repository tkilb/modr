# Plan: move the intake fairing's tail out of the main wheel wells (2026-12-24)

Status: proposed, not started.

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
2. In `src/build.py`, remove `TRIM0`, `TRIM1`, `trim_x` and the slanted cut, so the wheel doors are full rectangles again.
3. If the wheel still crosses a fairing face buried inside the wing, cut that face at the skin line. Cut exactly along
   the line, or a hole opens under the folded gear.
4. Add the main gear against both fairings, through the whole retraction, to the clip check.
5. Build, and compare before and after views from below. The owner judges the new shape before it is committed.
6. Update `STATE.md`, `docs/vagabond.blend` and `docs/renders/`.

## Done when
- The clip check, including the new gear test, reports 0 hits on both sides.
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

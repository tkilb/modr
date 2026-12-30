# In-game animation and the Ifrit's flight controls (researched 2026-12-28)

Sources: AssetRipper prefab data (`Multirole1`, `VTOLTrainer1`, `SmallFighter1`), third-party mods, the public wiki. No DLLs or
exported scripts were read. **Nothing here has been tried in game with our model.** "Inferred" marks what is not read from data.

## How parts move
Stock components rotate or move named transforms; there are no animation clips. Each moving piece needs its own mesh under a pivot.
Today `unity/Editor/VagabondMod.cs` loads static groups by material, so **the first job is exporting named parts with pivots and parents**.

| Part | Component (stock values) |
|---|---|
| Surfaces | `ControlSurface`: `visibleMesh` (`*_hinge2`), `attachedSurface`, `servoSpeed`, pitch/roll/yaw ranges. Hinges: `X_hinge1` (orientation) / `X_hinge2` (mesh) |
| Flaps, slats | `HighLiftDevice.movingParts`: retracted and deployed angles and positions |
| Gear | `LandingGear`: `gearHinge`, `foldDegrees`, `foldSpeed`, `hingeFoldMotion`, `strutRotation`, `unsprung`, `suspensionTravel`, `wheels`, `axle`, `joints` (torque link), `movingParts` (brace), `steering`, `steeringLock` |
| Gear doors | `LandingGear.gearDoors`: `closedAngle`, `openAngle` only (local Z) |
| Bay doors | `BayDoor` (Vortex): `hingeAngle`, `openSpeed`, `closeSpeed`, listed in `WeaponManager` hardpoints |
| VTOL (Vagrant) | `DuctedThrustSystem.swivelTransforms`: `swivelDegrees`, `swivelGain`, `yawSwivel`, `swivelRate` |
| Ram | cylinder and rod aimed at each other with `AimConstraint`, as the stock airbrake pistons |

Likely needs a plugin: our staged gear door sequence, strut shortening during retraction, staged nozzle and vent motion. Keyed to the
private `foldAmount` in `LateUpdate`, as the MiG-29 mod does (github.com/IornMan1213/MiG29-NuclearOption).

## Ifrit control surfaces
No rudders (the tails are ruddervators) and no `Airbrake` component.

| Surface | Mix, degrees | Servo speed | Hinge |
|---|---|---|---|
| V tail | pitch -35, yaw +10/-10 | 60 | canted about 43 degrees |
| Ailerons | roll ∓30 | 45 | swept about 18 degrees |
| Split flaps | roll ∓20, split 25, `splitDrag` .05, `yawSplitFactor` ∓1 | 70 | about lateral |

## Behaviour with airspeed
- **High lift** (one per wing): deploys at 100, retracts at 130 (m/s, inferred). Flaps x -20, leading edges x +25, `deployedArea` 6,
  `alphaMin` 0. The flap hinge sits under the roll hinge, so droop and roll add. Vagrant: flap -30, sliding slats, 120/135, area 1.
- **Vectoring** fades out by `thrustVectoringMaxAirspeed` 250 (m/s, inferred). The fade's shape is in code.
- **Airbrake:** the split flaps, extended at zero throttle (wiki; threshold in code).
- **Fly-by-wire** (`ControlsFilter.flyByWire`):

| Field | Ifrit | Vagrant |
|---|---|---|
| `gLimitPositive` | 9 | 8 |
| `alphaLimiter` / strength | 27 / .05 | 15 / .08 |
| `cornerSpeed` | 160 | 160 |
| `postStallManeuverSpeed` | 190 | 180 |
| `maxRollSpeed` | 300 | 250 |
| `takeoffSpeed` | 40 | 45 |
| `pidTransitionSpeed` | 150 | 100 |
| max pitch / roll rate | .75 / 10 | 1 / 8 |
| `pFactorFast` / `iFactor` / `dFactorFast` | 6 / 0 / 1.5 | 10 / .1 / .8 |
| roll trim rate and limit | .1 | .05 |

Ifrit `forwardFlightController.referenceAirspeed` 180. PIDs (P/I/D): pitch .07/.03/.015, yaw .05/.01/0, roll .015/.001/.005. Hover
controller and auto-hover off.

Not visible: how these speeds blend gains or deflection, the limiter logic, when the pitch limiter allows post-stall. No deflection-by-speed
or altitude curve on these components. Lift and drag curves are in `Multirole1_parameters.asset`, not analysed.

## Ifrit thrust vectoring (2D)
Per engine, on `Turbojet`: `thrustVectoring` (15, 0, +15) left, (15, 0, -15) right; `thrustVectoringGain` (2, 1, 5);
`vectoringTransforms` upper petal, lower petal, `thrustTransform`; petal pivots ±.5 m from the axis. Inferred: x pitch, z differential for
roll, no yaw. No petal open/close motion is wired.

## For the Vagabond (untested)
1. All-moving V fins with the Ifrit's mix on canted hinges; remove or zero the Vagrant's rudder and elevator.
2. Add aileron and split-flap surfaces with nested hinges, and the `HighLiftDevice` entries. Split halves are separate meshes.
3. Decide whether split flaps replace the Vagrant's `Airbrake`.
4. `alphaLimiter` and PIDs can be tuned like our other numbers (now 20 and 9 g); copied gains may oscillate on our airframe.
5. Vectoring: our `Turbofan` has the fields, all zero; unknown whether it honours them. Differential roll needs two engines with opposite
   signs, so two real `Turbojet`s or a plugin. Keep the turbofan: the 0.6.0 turbojet swap broke the hover jets.
6. `DuctedThrustSystem` already rotates `thrustTransform_main`: put vectoring on a child transform under each swivel.

**Test result (0.17.0, flown 2026-12-28):** the Vagrant's `Turbofan` does drive `vectoringTransforms`. With (15, 0, 0), gain (2, 0, 0) and
max airspeed 250, the probe logged the thrust line at -15 to +10 degrees, and 0 above 250 m/s (flown to 460). No mod errors; the owner: "seems to
fly okay". Not checked: that the tilt's direction matches the stick, or how much pitch authority it adds. For animation only, list the
petals and leave the thrust line out (untested).

**Order of work:** part hierarchy export, surfaces and flaps, gear, gear doors (stock, then plugin), bay doors (when weapons are in scope), VTOL.

## V fin movement: clearance study (2026-12-30, mockup on the v91 model, not built, not tried in game)
Fin turns about its own span axis (41 degrees of cant). Heights `u` are measured along the fin from its datum, as `SEAT_U` is.
- As built (v91): turning swings the root's front corner into the wing root. A plinth alone would need to be about 0.5 m tall for 35 degrees.
- Workable: root straight at u -.11; front cut back at 45 degrees from y -6.30; fixed flat-topped plinth up to u -.116 (about 14 cm tall);
  pivot at y -6.6. Mockup clears the body to 40 degrees either way, both fins; at 45 degrees one direction touches.
- Checked against the `body` mesh only, not the paddles, the other fin or stores.
- Open: the pivot is our assumption; whether the game adds pitch (35) and yaw (10) to 45 degrees is unknown.

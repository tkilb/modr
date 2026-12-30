# Subplan: power tuning (final housekeeping, 2026-12-27)

**Do not start** until the weapons are dialed in, loaded and tested in game. This is the last pass: payload changes
the weight, so it changes every number below.

## Where it stands (0.16.0)

Turbofan 200 kN plus 20 kN of burners (`Thrust`, `Burner` in `unity/Editor/VagabondMod.cs`). Owner: "it thrusted
really fast".

| | Vagrant | Vortex | Vagabond | Revoker | Ifrit |
|---|---|---|---|---|---|
| Thrust, dry / afterburner | 96 kN / none | 100 / 135 kN | 200 / 220 kN | 95 / 145 kN | 200 / 274 kN |
| Empty mass | 6.2 t | 9.6 t | 13.0 t | 9.2 t | 16.8 t |
| Thrust to weight, half fuel, dry | 1.22 | 0.92 | 1.27 | 0.89 | 0.97 |
| Thrust to weight, half fuel, afterburner | none | 1.25 | 1.40 | 1.36 | 1.33 |

From the game's part data and the build settings, not from timed runs. Forward flight only: the Vortex's lift fan and
hover jets are not counted.

## True VTOL at heli bases (option B, chosen 2026-12-29, not built)

Goal: take off vertically after rearming at a forward heli base, up to the 22 t maximum. No model work.

Change: in `Tune` (`unity/Editor/VagabondMod.cs`), scale the hover system's `thrustAtAirspeed` curve by a further 1.2
on top of the engine's factor. `Thrust` stays 200 kN. At a thrust to weight of 1.1, 22 t needs 237 kN against 200 now
(an estimate from the build settings, not flown).

- [ ] First check what the curve drives: it may not add lift, or may add forward speed too.
- [ ] Build, then lift off at 22 t at a heli base.
- [ ] Confirm the heli base rearms the Vagabond.
- [ ] If it doesn't lift: raise `Thrust` to 240 kN and add drag to hold the top speed down.

## To decide

- [ ] Keep 200 + 20 kN, or move to 180 + 40 kN: same 220 kN with afterburner, 1.15 dry at half fuel (a bit below the
  Vagrant), a more noticeable afterburner, less hover margin (hover runs on the turbofan).
- [ ] Recheck the table with a real loadout, then check hover and takeoff at max weight.
- [ ] Settle the price for the power: see "justify the VTOL power" in [PLAN.md](PLAN.md).
- [ ] Power may need to come down (owner, 2026-12-28, after flying 0.17.0 with pitch vectoring: "it felt fine, we may have to tune the power down").

The target stays: as easy to fly as the Vagrant, as fast and capable as the Revoker, and better to fly than the Vortex.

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

## To decide

- [ ] Keep 200 + 20 kN, or move to 180 + 40 kN: same 220 kN with afterburner, 1.15 dry at half fuel (a bit below the
  Vagrant), a more noticeable afterburner, less hover margin (hover runs on the turbofan).
- [ ] Recheck the table with a real loadout, then check hover and takeoff at max weight.
- [ ] Settle the price for the power: see "justify the VTOL power" in [PLAN.md](PLAN.md).
- [ ] Power may need to come down (owner, 2026-12-28, after flying 0.17.0 with pitch vectoring: "it felt fine, we may have to tune the power down").

The target stays: as easy to fly as the Vagrant, as fast and capable as the Revoker, and better to fly than the Vortex.

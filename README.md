# Chaotic Lorenz Circuit

An open-hardware analog Lorenz system with a **measurable answer**: the board is designed to calibrate its own equations, so its unstable fixed points and eigenvalues can be worked out with a stated uncertainty, independently of its chaotic data. Companion to the [Chaotic Jerk Circuit](https://github.com/martykube/chaotic-jerk-circuit).

    x' = 10 (y - x)     y' = x (28 - z) - y     z' = x y - (8/3) z        (one time unit = 35 ms, nominal)

Three op-amp integrators and two AD633 multipliers. The curved (product) terms are the point: the jerk circuit's equations are straight-line near its fixed points, and these are not.

**Calibration idea:** switches freeze two of the three signals at whatever values they have, release the third, and record how it moves. Repeating that many times measures each equation.

| Path | What |
|---|---|
| `circuit/DESIGN.md` | Design notes and decisions |
| `circuit/design.py` | Component values |
| `circuit/spice_core.py` | ngspice check of the core |
| `circuit/calib.py` | Simulated calibration and its error |
| `circuit/truth_mc.py` | Uncertainty without calibration |
| `circuit/pick_resistors.py` | Search for in-stock precision resistors |

Status (2026-12-15): core simulated; schematic drawn and checked in simulation; layout done and JLC files built, not ordered; firmware not started. Nothing built or measured yet.

## Licences
- Hardware (everything under `circuit/`): **CERN-OHL-S-2.0**
- Firmware and software (`firmware/`, `bench/`, scripts): **MIT**

See `LICENSE.md`.

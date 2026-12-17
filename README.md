# Chaotic Lorenz Circuit

<img src="circuit/art/badge.png" align="right" width="150" alt="The Chaotic Lorenz badge from the back of the board">

An open-hardware analog Lorenz system with a **measurable answer**: the board is designed to calibrate its own equations, so its unstable fixed points and eigenvalues can be worked out with a stated uncertainty, independently of its chaotic data. Companion to the [Chaotic Jerk Circuit](https://github.com/martykube/chaotic-jerk-circuit).

    x' = 10 (y - x)     y' = x (28 - z) - y     z' = x y - (8/3) z        (one time unit = 35 ms, nominal)

Fixed points and eigenvalues worked out from these equations, step by step: [MATH.md](MATH.md).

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
| `firmware/` | Pico 2 firmware and its USB protocol |
| `bench/capture.py` | Record calibrations and chaotic runs (`--fake` needs no board) |
| `bench/fit_cal.py` | Calibration runs -> equations, fixed points, eigenvalues |
| `bench/test_firmware.py` | Tests the firmware code against simulated boards |

Status (2026-12-15): core simulated; schematic drawn and checked in simulation; 5 boards ordered from JLC; firmware and capture tools written and tested against a simulated board. Nothing measured on real hardware yet.

## Licences
- Hardware (everything under `circuit/`): **CERN-OHL-S-2.0**
- Firmware and software (`firmware/`, `bench/`, scripts): **MIT**

See `LICENSE.md`.

## Live view

No oscilloscope needed: `python3 bench/live.py`, then open http://localhost:8765. It shows the attractor as it is drawn, can replay the last two seconds 10 or 50 times slower, and has a full-screen view for filming. Add `--fake` to try it without a board. Needs numpy and pyserial. It saves nothing, and only one program can use the board at a time, so stop it before running `capture.py`.

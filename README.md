# Chaotic Lorenz Circuit

**The Lorenz butterfly on a circuit board.** Lorenz's 1963 equations are the best-known chaotic system there is; this board solves them in real time with op-amps and analog multipliers, and a Raspberry Pi Pico 2 records all three variables over USB. It is built for anyone who estimates fixed points and their stability from data: a real, noisy, physical system whose answer is known, because the board measures its own equations, so you can test a method against hardware instead of only against simulations. Here is the board:

<p align="center"><img src="circuit/render/lorenz-angle.png" width="54%" alt="3D render of the assembled board"> <img src="circuit/render/lorenz-top.png" width="40%" alt="3D render, top view"></p>
<p align="center"><sub>KiCad 3D renders of board v1.0.</sub></p>

An open-hardware analog Lorenz system with a **measurable answer**: the board is designed to calibrate its own equations, so the board's unstable fixed points and eigenvalues can be worked out with a stated uncertainty, independently of its chaotic data.

We know the answer because we know the equations. Every part obeys a known constitutive law (resistors, integrating capacitors, op-amps, and multipliers computing W = XY/10 V), so the circuit's ODEs can be written down from first principles, with coefficients known to within the component tolerances, and solved for the board's fixed points and eigenvalues. On top of that, the board measures its own coefficients, which narrows them further. Few experimental chaotic systems offer that: a real, noisy, physical system whose governing equations are known from first principles, with only their coefficients measured, on the board itself. That gives three levels of answer: the circuit equations, the same equations fitted to this board, and whatever a method recovers from the recorded time series alone. The board bridges the gap between simulations, where the answer is exact, and real-world data, where nobody knows it.

**Three answers from one board:**
1. **The circuit equations**, from the schematic ([MATH.md](MATH.md)).
2. **The same equations fitted to this board**, in the volts it records: the answer key.
3. **What a method recovers from the recording alone**; compare it with 2.

The board is an analog simulation: three op-amp integrators and two analog multipliers obey the Lorenz differential equations in real time:

<p align="center"><img src="circuit/doc/math/lorenz-circuit.svg" width="90%" alt="Simplified schematic: three op-amp integrators and two AD633 multipliers"></p>
<p align="center"><sub>The circuit, simplified: each integrator is one differential equation (details in <a href="MATH.md">MATH.md</a>).</sub></p>


    x' = 10 (y - x)     y' = x (28 - z) - y     z' = x y - (8/3) z        (one time unit = 35 ms, nominal)

The circuit, the fixed points and eigenvalues, and how the board measures its own equations, step by step: [MATH.md](MATH.md).

Companion to the [Chaotic Jerk Circuit](https://github.com/martykube/chaotic-jerk-circuit). Status: board v1.0, fabricated and assembled by JLCPCB.

## First results (board v1.0, 2026-12-27)

<p align="center"><img src="doc/results/first-light-board1.png" width="100%" alt="Board 1 first light: the Lorenz butterfly in X vs Z, and two seconds of X, YM and Z"></p>
<p align="center"><sub>Board 1, first light: the butterfly (X vs Z) and two seconds of the three recorded signals, 5 kS/s.</sub></p>

Two boards built so far. Each board's own calibration (level 2) against the design (level 1), growth rate and rotation at the two outer fixed points $C_\pm$, per time unit:

| | $C_+$ | $C_-$ |
|---|---|---|
| Design | 0.093 ± 10.22 i | 0.093 ± 10.22 i |
| Board 1 (three calibrations agree within 0.3 %) | 0.090 ± 10.07 i | 0.077 ± 10.08 i |
| Board 2 | 0.097 ± 10.05 i | 0.077 ± 10.07 i |

Both boards rotate about 1.5 % slower than the design, and on both $C_+$ grows faster than $C_-$; that asymmetry is not explained yet. Details in [MATH.md](MATH.md) section 4.

## Calibrate it

The calibration measures the board's own equations, independently of its chaotic data:

1. Power the board for at least 10 minutes first (warm-up).
2. `python3 bench/capture.py cal --board N` runs the firmware's hold-and-release sequence: switches freeze two of the three signals, release the third, and record how it moves; 120 releases per signal, about a minute.
3. `python3 bench/fit_cal.py data/bench/boardN/*-cal-*.npz` fits each equation from its releases and prints the board's fixed points and eigenvalues, in the raw ADC volts the recordings use.
4. `python3 bench/capture.py session --board N` does a calibration, 5 chaotic runs of 62 s, and a second calibration, so drift during the session shows.

## Build one

Everything needed to have this board made, and to run it, is in this repository.

1. **Order:** upload `circuit/kicad/jlcpcb/lorenz-gerbers-JLCPCB.zip` to JLCPCB, choose SMT assembly, and add `lorenz-BOM-JLCPCB.csv` and `lorenz-CPL-JLCPCB.csv` from the same folder. Check part orientation in JLC's preview (`circuit/DESIGN.md` lists what to check).

   **Why JLCPCB:** it is the easy choice because of parts. It builds the board and assembles it from its own LCSC parts stock in one order, and the BOM here already lists LCSC part numbers, so nothing has to be sourced separately. Any PCB fab can make the bare board from the Gerbers, though (4 layers). US shops include [OSH Park](https://oshpark.com) (Oregon, bare boards), [Advanced Circuits](https://www.4pcb.com) (Colorado, fabrication and assembly), [Sierra Circuits](https://www.protoexpress.com) (California, fabrication and assembly) and [MacroFab](https://www.macrofab.com) (Texas, assembly). For assembly elsewhere you need manufacturer part numbers rather than LCSC numbers. Each LCSC number's page on lcsc.com gives the manufacturer part; a cross-referenced BOM is on the to-do list.
2. **Solder:** JLC places the surface-mount parts only. Hand-solder U5 (the ±15 V supply module), the Pico 2 socket strips and J1 (parts in `circuit/DESIGN.md`). That is all the hand work. Goal for the next revision: none, with an SMT supply module (or JLC through-hole assembly) and the Pico mounted by its castellated edge.
3. **Flash:** plug in a Raspberry Pi Pico 2 with headers; build and flash `firmware/` (`firmware/README.md`).
4. **Run:** `python3 bench/live.py` to watch the attractor; `python3 bench/capture.py` to record calibrations and chaotic runs.
5. **The answer:** `python3 bench/fit_cal.py` turns calibration runs into the board's equations, fixed points and eigenvalues, with uncertainty; [MATH.md](MATH.md) works them out from the equations.

## What is in this repository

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

## The artwork

<p align="center"><img src="circuit/art/badge.png" width="160" alt="The Chaotic Lorenz badge: the Lorenz butterfly"></p>

<p align="center">
  <img src="circuit/render/lorenz-bottom.png" width="60%" alt="3D render of the back of the board">
</p>

The back carries the house badge with the simulated Lorenz attractor in exposed copper (gold with an ENIG finish, silver with HASL), a dedication to Dr. Edward N. Lorenz (1917–2008), and the warning NOT TO BE USED FOR WEATHER FORECASTING (or navigation). Art sources and generator: `circuit/art/`.

## Licences
- Hardware (everything under `circuit/`): **CERN-OHL-S-2.0**
- Firmware and software (`firmware/`, `bench/`, scripts): **MIT**

See `LICENSE.md`.

## Live view

No oscilloscope needed: `python3 bench/live.py`, then open http://localhost:8765. It shows the attractor as it is drawn, can replay the last two seconds 10 or 50 times slower, and has a full-screen view for filming. Add `--fake` to try it without a board. Needs numpy and pyserial. It saves nothing, and only one program can use the board at a time, so stop it before running `capture.py`.

---

<p align="center"><sub><i>No meteorologists were harmed in the making of this board. Several showed sensitive dependence on initial conditions, but stayed on the attractor.</i></sub></p>
